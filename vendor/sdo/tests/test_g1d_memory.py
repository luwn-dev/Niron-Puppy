"""Native NAS3 memory addressing, independent encoding oracles and execution."""
import argparse
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

from test_g1c import elf_text, REGS
from test_g1d import ROOT, G, CR, TARGETS, execute, materialize, hex_image, run, verify_image

NAS3 = G / "nas3"


def verify_encodings(nas3, folder, arch):
    tokens, asm = [], []
    for op in ("ld", "st"):
        if arch == "x64":
            for i, reg in enumerate(REGS):
                for j, base in enumerate(REGS):
                    for off in (0, 127, -128, -2147483648, 2147483647):
                        tokens.append(f"{arch}.{op}:r{i},r{j},{off & 0xffffffff:08x}")
                        mem = f"[{base}{off:+}]"
                        asm.append("{disp32} mov " + (f"{reg},{mem}" if op == "ld" else f"{mem},{reg}"))
        else:
            for i in range(31):
                for j in range(32):
                    base = "sp" if j == 31 else f"x{j}"
                    for off in (-256, -255, -128, -8, -1, 0, 1, 7, 8, 248, 255, 256, 32760):
                        tokens.append(f"{arch}.{op}:x{i},{base},{off & 0xffff:04x}")
                        scaled = off >= 0 and off % 8 == 0
                        mnemonic = ("ldr" if op == "ld" else "str") if scaled else ("ldur" if op == "ld" else "stur")
                        asm.append(f"{mnemonic} x{i},[{base},#{off}]")
    if arch == "a64":
        for op in ("add", "sub"):
            for off in range(0, 4096, 16):
                tokens.append(f"a64.sp{op}:{off:03x}")
                asm.append(f"{op} sp,sp,#{off}")
    for start in range(0, len(tokens), 500):
        f, obj, raw = (folder / x for x in ("memory.S", "memory.o", "memory.bin"))
        f.write_text((".intel_syntax noprefix\n" if arch == "x64" else "") +
                     ".text\n" + "\n".join(asm[start:start+500]) + "\n")
        if arch == "x64":
            sp.run(["as", "--64", "-o", str(obj), str(f)], check=True)
            sp.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(raw)], check=True)
            expected = raw.read_bytes()
        else:
            sp.run(["clang", "--target=aarch64-linux-gnu", "-c", str(f), "-o", str(obj)], check=True)
            expected = elf_text(obj)
        actual = bytes.fromhex(execute(nas3, " ".join(tokens[start:start+500]).encode()).decode())
        assert actual == expected, (arch, start)
    print(arch, len(tokens), "memory instruction encodings match oracle")


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        seed = materialize(folder / "seed", hex_image(G / "seed/x86_64-linux.hex"))
        nas0 = materialize(folder / "nas0", execute(seed, (G / "assembler/x86_64-linux.hex").read_bytes()))
        nas1 = materialize(folder / "nas1", execute(seed, (G / "nas1/x86_64-linux.hex").read_bytes()))
        nas2 = materialize(folder / "nas2", execute(seed, (G / "nas2/x86_64-linux.hex").read_bytes()))
        expected = execute(seed, (NAS3 / "x86_64-linux.hex").read_bytes())
        assert len(expected) == 1213
        assert hashlib.sha256(expected).hexdigest() == "64dd7ffdf84421f49457d71fa3fe7f565dc838ab6280c41d17507a18c4ea05af"
        nas3 = materialize(folder / "nas3", expected)

        def assemble(data):
            return execute(nas0, execute(nas1, execute(nas2, execute(nas3, data))))

        source = (NAS3 / "x86_64-linux.nas3").read_bytes()
        for generation in range(1, 4):
            actual = assemble(source)
            assert actual == expected, (generation, len(actual))
            nas3 = materialize(folder / f"nas3-{generation}", actual)
        for data in ("x64.ld:r16,r0,00000000", "a64.st:x31,sp,0000",
                     "a64.ld:x0,x31,0000", "a64.ld:x0,sp,0101", "a64.ld:x0,sp,feff", "a64.spadd:001", "a64.spsub:1000", "a64.ld:x0,x1,8000",
                     "x64.ld:r00,r1,00000000", "x64.ld:r0,r1,0",
                     "x64.ld:r0,r1,gggggggg", "x64.ld:"):
            assert run(nas3, data.encode()) == (2, b""), data
        for data, code in ((b" " * 65536, 0), (b" " * 65537, 3),
                           (b"x64.ld:r0,r4,00000000 " * 2730, 0),
                           (b"x64.ld:r0,r4,00000000 " * 2731, 3)):
            status, result = run(nas3, data)
            assert status == code and (code == 0 or not result), (len(data), status)
        assert execute(nas3, b":a # comment\nx64.add:r0,r1 ret") == b":a x64.add:r0,r1 ret "
        for arch in ("x64", "a64"):
            verify_encodings(nas3, folder, arch)
        packer = materialize(folder / "crystal-pack", assemble((CR / "x86_64-linux.nas2").read_bytes()))
        for target, (mode, arch, name) in TARGETS.items():
            payload = assemble((ROOT / "examples" / f"memory42-{arch}.nas3").read_bytes())
            program = execute(packer, mode + payload)
            verify_image(target, program, payload)
            path = materialize(output / name.replace("return42", "memory42"), program)
            if target == "x86_64-linux":
                assert run(path) == (42, b"")
    print("NAS3: native bootstrap, memory instruction oracles, bounds and execution passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output:
        build(args.output)
    else:
        with tempfile.TemporaryDirectory() as temp:
            build(Path(temp))


if __name__ == "__main__":
    main()
