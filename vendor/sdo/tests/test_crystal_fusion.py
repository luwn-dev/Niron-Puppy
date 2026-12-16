"""Pin-tested Genesis P0/L1/L0 + actual D1 and streaming Crystal ELF.

Fixture-only named-bundle construction, not a general verified IR emitter.
All machine-code generators and linking/formatting stages are native.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, execute, materialize, hex_image, run
from test_g1d_layout import check_elf, request as elf_request
from test_crystal_direct import request as direct_request

PINNED = {
    "producer": (952, "ccc05466ca3625524e3918a9965b73e12eb857a31ee79a4b9d15291ec3298850"),
    "modules": (1219, "530923fc7a5141fdea140e0e82622bde703b2377e4415040299e040998311b6a"),
    "link": (937, "8522912b2ed388933a28142993f3df4fc4fa818f458f372dca03a8764201a0fa"),
}


def words(*v):
    return struct.pack("<" + "Q" * len(v), *v)


def name_bytes(name):
    return name.encode("ascii").ljust(32, b"\0")


def named_bundle(modules, base, budget):
    return b"".join([
        b"NIRONP1\0",
        words(budget, base, len(modules),
              sum(len(s) for _, _, s, _ in modules),
              sum(len(r) for _, _, _, r in modules)),
        b"".join(words(len(code), align, len(s), len(r)) for code, align, s, r in modules),
        b"".join(words(off)+name_bytes(name) for _, _, s, _ in modules for off, name in s),
        b"".join(words(off)+name_bytes(name)+words(kind)
                 for _, _, _, r in modules for off, name, kind in r),
        b"".join(code for code, _, _, _ in modules),
    ])


def seek_run(exe, data):
    with tempfile.TemporaryFile() as inp:
        inp.write(data)
        inp.seek(0)
        a = sp.run([str(exe)], stdin=inp, capture_output=True, timeout=30)
        return a.returncode, a.stdout


def bootstrap(folder):
    seed = materialize(folder/"seed", hex_image(G/"seed/x86_64-linux.hex"))
    nas0 = materialize(folder/"nas0", execute(seed, (G/"assembler/x86_64-linux.hex").read_bytes()))
    tools = {}
    for component, (size, digest) in PINNED.items():
        src = G/"fusion"/component/"x86_64-linux"
        image = execute(seed, src.with_suffix(".hex").read_bytes())
        assert len(image) == size and hashlib.sha256(image).hexdigest() == digest
        assert execute(nas0, src.with_suffix(".nas0").read_bytes()) == image
        obj, raw = folder/"audit.o", folder/"audit.bin"
        sp.run(["as", "--64", "-o", str(obj), str(src.with_suffix(".S"))], check=True)
        assert not sp.check_output(["nm","-u",str(obj)]).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(obj),str(raw)],check=True)
        assert raw.read_bytes() == image
        tools[component] = materialize(folder/component,image)
    for key, path in (("direct","direct_reg"),("elf","stream_elf")):
        src = ROOT/"crystal"/path/"x86_64-linux.hex"
        tools[key] = materialize(folder/key,execute(seed,src.read_bytes()))
    return tools


def linked(tools, modules, base, budget):
    result, indexed = seek_run(tools["producer"],named_bundle(modules,base,budget))
    assert result == 0
    result, manifest = seek_run(tools["modules"],indexed)
    assert result == 0
    result, image = seek_run(tools["link"],manifest)
    assert result == 0
    assert struct.unpack_from("<3Q",manifest) == (budget,base,len(image))
    return image


def build(output):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        tools = bootstrap(Path(temp))
        budget = 16 << 20
        # The x64 caller aligns the stack for SysV before call. The ARM64
        # caller saves LR before BL and restores it before RET.
        for mode, target, stem, caller, patch, kind, align in (
            (120,b"x","fusion-rel42-x86_64-linux","4883ec08 e800000000 4883c408 c3",5,1,16),
            (120,b"x","fusion-abs42-x86_64-linux","4883ec08 48b80000000000000000 ffd0 4883c408 c3",6,0,131072),
            (97,b"a","fusion-rel42-aarch64-linux","fd7bbfa9 00000094 fd7bc1a8 c0035fd6",4,4,131072),
        ):
            # Crystal G1d.6b's current payload base (288-byte header +
            # 34-byte x64 / 40-byte A64 ABI entry stub). Explicitly checked
            # below via the actual writer and its independent ELF oracle.
            base = 0x400000+288+(34 if mode == 120 else 40)
            callee = execute(tools["direct"],direct_request(target,0,[19,23,(2,)]))
            code = bytes.fromhex(caller)
            modules = [(code,1 if mode == 120 else 4,[(0,"entry")],[(patch,"answer",kind)]),
                       (callee,align,[(0,"answer")],[])]
            image = linked(tools,modules,base,budget)
            callee_off = len(code)+(-(base+len(code)))%align
            assert image[callee_off:] == callee
            if kind == 0:
                assert struct.unpack_from("<Q",image,patch)[0] == base+callee_off
            elif kind == 1:
                assert struct.unpack_from("<i",image,patch)[0] == callee_off-patch-4
            else:
                assert struct.unpack_from("<I",image,patch)[0] == 0x94000000 | ((callee_off-patch)//4)
            assert not any(image[len(code):callee_off])
            req = elf_request(mode,budget,image,b"\0",b"",1)
            app = execute(tools["elf"],req)
            check_elf(app,mode,image,b"\0",b"",1)
            assert app == execute(tools["elf"],req)
            path = materialize(output/stem,app)
            if mode == 120:
                assert run(path) == (42,b"")
            if align == 131072:
                assert len(image)>65536

        bad = [(bytes(8),1,[(0,"entry")],[(0,"missing",0)])]
        assert seek_run(tools["producer"],named_bundle(bad,0x400142,budget)) == (2,b"")
    print("Genesis P0/L1/L0 + real Crystal D1 and streaming ELF: native x64 execution, AArch64 artifact, ABS64/REL32/BL, large image, pinned reproduction")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--execute-arm",action="store_true")
    args = parser.parse_args()
    if args.execute_arm:
        path = args.output/"fusion-rel42-aarch64-linux"
        path.chmod(0o755)
        assert run(path) == (42,b"")
        print("AArch64: native Genesis-linked Crystal program returned 42")
    else:
        build(args.output)


if __name__ == "__main__":
    main()
