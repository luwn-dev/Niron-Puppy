"""Independent B0/E0 audit and offline driver regression.

Python creates inputs and independent expected outputs. The driver invokes
only native D1, B0/E0, Genesis P2/P1/L1/L0, and Crystal ELF.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, execute, materialize, run
from test_g1d_layout import check_elf, request as elf_request
from test_crystal_fusion import bootstrap, linked, named_bundle, words
from test_crystal_direct import request as direct_request

BINDER = ROOT/"crystal/binder/x86_64-linux"
DRIVER = ROOT/"crystal/binder/compile.sh"
PINNED = {
    "binder": (BINDER,1816,"4e9646954c0685206101ca7e98e6c0703686478d9188fa31db904bce8227b1d3"),
    "p1": (G/"fusion/producer/indexed/x86_64-linux",1050,"b2eb82fa0a7afdd7f76876c2826f8855a65c0bd915b2b124b013b1ecf6c76b0c"),
    "p2": (G/"fusion/producer/sort/x86_64-linux",1295,"9236594677b5c04730fffb36d125ab3155dd986c3d1d876a0bbe3225f3aeb220"),
}


def audit(folder):
    tools = bootstrap(folder)
    seed, nas0 = folder/"seed",folder/"nas0"
    for key,(source,size,digest) in PINNED.items():
        image = bytes.fromhex(source.with_suffix(".hex").read_text())
        assert len(image) == size and hashlib.sha256(image).hexdigest() == digest
        assert execute(seed,source.with_suffix(".hex").read_bytes()) == image
        assert execute(nas0,source.with_suffix(".nas0").read_bytes()) == image
        obj, raw = folder/"new-audit.o",folder/"new-audit.bin"
        sp.run(["as","--64","-o",str(obj),str(source.with_suffix(".S"))],check=True)
        assert not sp.check_output(["nm","-u",str(obj)]).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(obj),str(raw)],check=True)
        assert raw.read_bytes() == image
        tools[key] = materialize(folder/key,image)
    return tools


def put(folder,name,data):
    p = folder/name
    p.write_bytes(data)
    return p


def driver(folder,mode,target,source,budget,sections,out):
    return sp.run(["sh",str(DRIVER),mode,target,str(folder/"seed"),
                   str(source),str(budget),str(sections),str(out)],
                  capture_output=True,timeout=60)


def native_binder(tool,mode,target,inp,fd3,fd4):
    with inp.open("rb") as f:
        p = sp.run(["sh","-c",'exec "$1" "$2" "$3" 3<"$4" 4<"$5"',
                    "sh",str(tool),mode,target,str(fd3),str(fd4)],
                   stdin=f,capture_output=True,timeout=10)
    return p.returncode,p.stdout


def build(output):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        tools = audit(folder)
        budget = 16 << 20
        budget_file = put(folder,"budget",words(budget))
        # RO and initialized RW plus BSS. The D1 leaf is pure; the named
        # fixture below observes the actual section bases.
        ro, rw, bss = words(19),words(23),8
        sections = put(folder,"sections",words(len(ro),len(rw),bss)+ro+rw)
        for target,mode,caller,patch,kind,alignment,raw in (
            ("x",120,"4883ec08 e800000000 4883c408 c3",5,1,1,
             "488b0748030648894608488b4608c3"),
            ("a",97,"fd7bbfa9 00000094 fd7bc1a8 c0035fd6",4,4,4,
             "020040f9230040f94000038b200400f9200440f9c0035fd6"),
        ):
            base = 0x400142 if target=="x" else 0x400148
            ir = direct_request(target.encode(),0,[19,23,(2,)])
            ir_file = put(folder,"expression",ir)
            callee = execute(tools["direct"],ir)
            raw_file = put(folder,"callee",callee)
            modules = [(bytes.fromhex(caller),alignment,[(0,"entry")],[(patch,"answer",kind)]),
                       (callee,16,[(0,"answer")],[])]
            # E0's output is independent of the test-only serializer.
            status,named = native_binder(tools["binder"],"e",target,raw_file,ir_file,budget_file)
            assert status==0 and named==named_bundle(modules,base,budget)
            image = linked(tools,modules,base,budget)
            expected = execute(tools["elf"],elf_request(mode,budget,image,ro,rw,bss))
            out = output/("binder-ir42-"+target)
            p = driver(folder,"ir",target,ir_file,budget_file,sections,out)
            assert p.returncode==0,p.stderr
            assert out.read_bytes()==expected
            check_elf(expected,mode,image,ro,rw,bss)
            assert driver(folder,"ir",target,ir_file,budget_file,sections,out).returncode==0
            assert out.read_bytes()==expected
            if target=="x":
                assert run(out)==(42,b"")
            # Named profile: a trusted ABI payload reads RO and RW, writes
            # BSS and returns the sum. No hardcoded absolute data addresses.
            raw_modules = [(bytes.fromhex(raw),alignment,[(0,"entry")],[])]
            source = put(folder,"named-input",named_bundle(raw_modules,0,budget))
            out = output/("binder-data42-"+target)
            p = driver(folder,"named",target,source,"-",sections,out)
            assert p.returncode==0,p.stderr
            image = linked(tools,raw_modules,base,budget)
            expected = execute(tools["elf"],elf_request(mode,budget,image,ro,rw,bss))
            assert out.read_bytes()==expected
            check_elf(expected,mode,image,ro,rw,bss)
            if target=="x":
                assert run(out)==(42,b"")
            # Large image, >256 names, nontrivial absolute alignment.
            if target=="x":
                wide = [(bytes.fromhex("4883ec08 48b80000000000000000 ffd0 4883c408 c3"),
                         1,[(0,"entry")],[(6,"answer",0)]),
                        (callee,131072,[(0,"answer")]+[(0,f"s{i}") for i in range(300)],[])]
                source = put(folder,"wide",named_bundle(wide,0,budget))
                out = output/"binder-large42-x"
                p = driver(folder,"named","x",source,"-",sections,out)
                assert p.returncode==0,p.stderr
                image = linked(tools,wide,base,budget)
                assert len(image)>65536
                assert out.read_bytes()==execute(tools["elf"],elf_request(mode,budget,image,ro,rw,bss))
                assert run(out)==(42,b"")

        # Stage failures must never replace a previously published output.
        out = put(folder,"sentinel",b"previous artifact")
        valid = put(folder,"valid",direct_request(b"x",0,[42]))
        invalid = put(folder,"invalid",b"x"+words(0)+b"\xff")
        tiny = put(folder,"tiny",words(1))
        short_budget = put(folder,"short-budget",b"\0"*7)
        bad_sections = put(folder,"bad-sections",words(1,0,1))
        wrong_base = put(folder,"bad-base",named_bundle([(b"\xc3",1,[],[])],1,budget))
        wrong_align = put(folder,"bad-align",named_bundle([(b"\xc3",16,[],[])],0,budget))
        unresolved = put(folder,"unresolved",named_bundle([(bytes(8),1,[],[(0,"missing",0)])],0,budget))
        for mode,target,src,bgt,sect in (
            ("ir","x",invalid,budget_file,sections),
            ("ir","a",valid,budget_file,sections),
            ("ir","x",valid,tiny,sections),
            ("ir","x",valid,short_budget,sections),
            ("ir","x",valid,budget_file,bad_sections),
            ("named","x",wrong_base,"-",sections),
            ("named","x",wrong_align,"-",sections),
            ("named","x",unresolved,"-",sections),
        ):
            p = driver(folder,mode,target,src,bgt,sect,out)
            assert p.returncode in (2,3),(p.returncode,p.stderr)
            assert out.read_bytes()==b"previous artifact"
            assert not list(folder.glob(".niron.*"))
        assert driver(folder,"ir","x",valid,budget_file,sections,valid).returncode==2
        assert valid.read_bytes()==direct_request(b"x",0,[42])

        # Binder finish rejects mismatched lengths/base/extent before output.
        code = b"\xc3"
        image = put(folder,"linked-code",code)
        manifest = words(budget,0x400142,len(code),0,0)+code
        valid_manifest = put(folder,"manifest",manifest)
        status,result = native_binder(tools["binder"],"f","x",valid_manifest,image,sections)
        assert (status,result)==(0,elf_request(120,budget,code,ro,rw,bss))
        for data,want in (
            (manifest[:-1],2),(manifest+b"x",2),
            (words(budget,0x400148,1,0,0)+code,2),
            (words(budget,0x400142,2,0,0)+code+b"\0",2),
            (words(1,0x400142,1,0,0)+code,3),
            (words(budget,0x400142,1,1<<63,0)+code,3),
        ):
            m = put(folder,"bad-manifest",data)
            assert native_binder(tools["binder"],"f","x",m,image,sections)==(want,b"")
        # Exact mapped image budget: 3 x 4096 pages for this one-byte code.
        for limit,want in ((12288,0),(12287,3)):
            m = put(folder,"exact",words(limit,0x400142,1,0,0)+code)
            status,result = native_binder(tools["binder"],"f","x",m,image,sections)
            assert status==want
            if status==0:
                assert result==elf_request(120,limit,code,ro,rw,bss)
            else:
                assert result==b""
    print("B0/E0: exact native reproduction, offline driver, D1 and named modules, large RX, RO/RW/BSS, transaction failures and budgets")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--execute-arm",action="store_true")
    args = parser.parse_args()
    if args.execute_arm:
        for stem in ("binder-ir42-a","binder-data42-a"):
            p = args.output/stem
            p.chmod(0o755)
            assert run(p)==(42,b"")
        print("B0/E0: native ARM64 IR and named section programs returned 42")
    else:
        build(args.output)


if __name__=="__main__":
    main()
