"""F2 sparse stream equivalence and benchmark (research candidate)."""
import random
import statistics
import subprocess as sp
import tempfile
import time
from pathlib import Path
from test_g1c import ROOT, materialize

def run(tool,data,mode="a"):
    p=sp.run([str(tool)]+([mode] if mode is not None else []),input=data,capture_output=True,timeout=10)
    return p.returncode,p.stdout

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        base=materialize(folder/"base",bytes.fromhex(
            (ROOT/"fused/sparse/x86_64-linux.hex").read_text()))
        src=ROOT/"fusion/direct/x86_64-linux.S"
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(src)],check=True)
        assert not sp.check_output(["nm","-u",str(folder/"audit.o")],text=True).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        image=(folder/"audit").read_bytes()
        tool=materialize(folder/"sparse",image)
        import re
        assert len(image)==3913
        assert bytes.fromhex(src.with_suffix(".hex").read_text())==image
        seed=materialize(folder/"seed",bytes.fromhex(
            (ROOT/"genesis/seed/x86_64-linux.hex").read_text()))
        assert run(seed,src.with_suffix(".hex").read_bytes(),None)==(0,image)
        for i in range(3):
            assert run(tool,src.with_suffix(".nas0").read_bytes(),"0")== (0,image)
            tool=materialize(folder/f"rebuilt{i}",image)
        rng=random.Random(826)
        cases=0
        def compare(data):
            nonlocal cases
            for mode in ("0","1","2","3","a"):
                expected=run(base,data,mode)
                actual=run(tool,data,mode)
                assert actual==expected,(mode,data[:80],actual[0],expected[0],actual[1][:32],expected[1][:32])
            cases+=1
        for data in (b"",b" "*65536,b" "*65537,b"00 "*21845,b"00 "*21846,
                     b"ret "*16384,b"ret "*16385,b":a :a",b"jmp:missing",
                     b":a jmp8:a",b"00 :a a64.b:a",b":a 00 a64.b:a",
                     b"00#comment\nret",b"a64.b.eq:end a64.nop :end",
                     b":a "+b"%a "*16383,b":a "+b"%a "*16384,
                     b":a "+b"!a "*16383,b":a "+b"00 "*127+b"!a",
                     b"00 "*127+b":a !a",b"00 "*127+b":a %a",
                     b":a "+b"&a "*16383,b" ".join(f":L{i}".encode() for i in range(256))+
                     b" "+b" ".join(f"&L{i}".encode() for i in range(256)),
                     b":a "+b" ".join(b"a64.b."+x+b":a" for x in
                         b"eq ne hs lo mi pl vs vc hi ls ge lt gt le".split()),
                     b" ".join(f"{i:02x}".encode() for i in range(256)),
                     b":a :a bad",b"00 a64.b:missing bad",b"jmp:missing :a :a"):
            compare(data)
        # Generated groups may contain all byte values, including FF, FE,
        # whitespace, comment introducers and NUL. The group count, not the
        # text scanner, determines their boundary. User FF is never a group.
        for value in range(256):
            compare(b"x64.movi:r15,"+f"{value:02x}".encode()*8+b" x64.ld:r0,r4,"+
                    f"{value:02x}".encode()*4+b" ret")
            compare(bytes([255,value])+b" ret")
            if value>=248:
                for second in range(256):
                    compare(bytes([value,second])+b" ret")
        for data in (b"\xff",b"\xffa",b"ff",b"\xff\xff",b"\xffa x64.movi:r0,1234",
                     b"x64.ld:r0,r4,ffffffff "*2731,
                     b"x64.movi:r0,ffffffffffffffff "*2184,
                     b"x64.movi:r0,ffffffffffffffff "*2185,
                     b"a64.ret "*5461,b"a64.ret "*5462,
                     b"x64.st:r0,r4,2320ff00 # boundary\nx64.add:r0,r1"):
            compare(data)
        for path in (ROOT/"examples").glob("*.nas*"):
            compare(path.read_bytes())
        for _ in range(400):
            data=b" ".join(rng.choices([b"00",b"FF",b"ret",b"nop",b":a",b"jmp:a",
                  b"x64.movi:r15,000000000000002a",b"x64.add:r0,r1",
                  b"a64.addi:x0,x1,001",b"x64.ld:r0,r4,00000000",b"a64.ld:x0,sp,0008"],k=rng.randrange(50)))
            compare(data)
            if data:
                p=rng.randrange(len(data))
                compare(data[:p]+bytes([rng.randrange(256)])+data[p+1:])
        for b in range(256):
            compare(b"00 "+bytes([b])+b"0")
        for mode in ("0","1","2","3","a"):
            with open("/dev/full","wb") as full:
                assert sp.run([str(tool),mode],input=b"00",stdout=full,timeout=10).returncode==1
        print("FUSION_CASES",cases,flush=True)
        workloads={
            "raw":b"00 "*21845,
            "mnemonic":b"ret "*16384,
            "mixed":b"x64.movi:r0,000000000000002a x64.st:r0,r4,00000000 x64.add:r0,r1\n"*512+b"ret",
            "jumps":b":a "+b"jmp:a "*8192,
            "arm":b":a "+b"00 00 00 00 a64.b:a "*1500,
        }
        for directory in ("unified","fused/compact","fused/sparse","adaptive/blocks","adaptive/blocks/decode","fusion/link","fusion/direct"):
            source=(ROOT/directory/"x86_64-linux.nas0").read_bytes()
            # Convert numeric labels to equivalent named labels for NAS1.
            named=re.sub(rb"@([0-9a-f]{2})\b",rb":L\1",source)
            named=re.sub(rb"([!%&])([0-9a-f]{2})\b",rb"\1L\2",named)
            expected=bytes.fromhex((ROOT/directory/"x86_64-linux.hex").read_text())
            assert run(base,named)==run(tool,named)==(0,expected)
            workloads["real_"+directory.replace("/","_")]=named
        for name,data in workloads.items():
            expected=run(base,data)
            assert expected[0]==0
            samples={"base":[],"direct":[]}
            paths={"base":base,"direct":tool}
            for _ in range(31):
                order=list(paths)
                rng.shuffle(order)
                for p in order:
                    t=time.perf_counter_ns()
                    assert run(paths[p],data)==expected
                    samples[p].append((time.perf_counter_ns()-t)/1e6)
            for p,v in samples.items():
                print("FUSION_BENCH",name,p,round(statistics.median(v),5),flush=True)
        import test_g1c,test_g1d_memory
        def adapter(mode):
            def checked(path,data):
                status,result=run(path,data,mode)
                assert status==0
                return result
            return checked
        test_g1c.execute=adapter("2")
        test_g1d_memory.execute=adapter("3")
        for arch in ("x64","a64"):
            test_g1c.verify_encodings(tool,folder,arch)
            test_g1d_memory.verify_encodings(tool,folder,arch)

if __name__=="__main__":
    main()
