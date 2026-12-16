"""Independent branch/comparison oracles and native cross-target loop demo."""
import argparse
from pathlib import Path
import subprocess as sp
import tempfile

from test_g1c import elf_text
from test_g1d import ROOT, G, CR, TARGETS, execute, materialize, hex_image, run, verify_image

CONDS = "eq ne hs lo mi pl vs vc hi ls ge lt gt le".split()


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        seed = materialize(folder / "seed", hex_image(G / "seed/x86_64-linux.hex"))
        paths = ["assembler", "nas1", "nas2"]
        nas0, nas1, nas2 = [
            materialize(folder / name, execute(seed, (G / sub / "x86_64-linux.hex").read_bytes()))
            for name, sub in zip(("nas0", "nas1", "nas2"), paths)
        ]

        def assemble(source):
            return execute(nas0, execute(nas1, execute(nas2, source.encode())))

        def oracle(tokens, asm, arch="a64"):
            source = folder / "oracle.S"
            obj = folder / "oracle.o"
            source.write_text(".text\n" + "\n".join(asm) + "\n")
            if arch == "a64":
                sp.run(["clang", "--target=aarch64-linux-gnu", "-c", str(source), "-o", str(obj)], check=True)
            else:
                sp.run(["as", "--64", "-o", str(obj), str(source)], check=True)
            assert assemble(" ".join(tokens)) == elf_text(obj), tokens[:4]

        tokens, asm = [], []
        for i in range(31):
            for j in range(31):
                tokens.append(f"a64.cmp:x{i},x{j}")
                asm.append(f"cmp x{i},x{j}")
            for imm in (0, 1, 0x123, 0xfff):
                tokens.append(f"a64.cmpi:x{i},{imm:03x}")
                asm.append(f"cmp x{i},#{imm}")
        for i in range(0, len(tokens), 500):
            oracle(tokens[i:i+500], asm[i:i+500])
        for cond in CONDS:
            op = "a64.b." + cond
            oracle([":start", op + ":end", "a64.nop", ":end", op + ":start", op + ":end"],
                   ["start:", f"b.{cond} end", "nop", "end:", f"b.{cond} start", f"b.{cond} end"])
        for cond in ("b", "ae", "be", "a", "l", "ge", "le", "g"):
            oracle([":start", "j" + cond + ":end", "nop", ":end", "j" + cond + ":start"],
                   ["start:", f"{{disp32}} j{cond} end", "nop", "end:", f"{{disp32}} j{cond} start"], "x64")
        for bad in ("a64.cmp:x31,x0", "a64.cmpi:x0,1000", "a64.cmpi:x0,fff0", "a64.cmp:x0,x1,x2"):
            assert run(nas2, bad.encode()) == (2, b""), bad
        for bad in ("a64.b.eq:missing", "00 a64.b.lt:end :end", "a64.b.eq:end 00 :end"):
            assert run(nas0, execute(nas1, bad.encode())) == (2, b""), bad
        for bad in ("a64.b.al:label", "a64.b.nv:label"):
            assert run(nas1, bad.encode()) == (2, b""), bad
        # Maximal output within 64 KiB; the far branch still fits imm19.
        source = b"@00 " + b"G01" * 16383 + b"@01 G00"
        code = execute(nas0, source)
        assert len(code) == 65536
        assert int.from_bytes(code[:4], "little") == 0x54000000 | (16383 << 5)
        assert int.from_bytes(code[-4:], "little") == 0x54000000 | ((-16383 & 0x7ffff) << 5)

        packer = materialize(folder / "crystal-pack", assemble((CR / "x86_64-linux.nas2").read_text()))
        for target, (mode, arch, name) in TARGETS.items():
            payload = assemble((ROOT / "examples" / f"loop42-{arch}.nas2").read_text())
            program = execute(packer, mode + payload)
            verify_image(target, program, payload)
            path = materialize(output / name.replace("return42", "loop42"), program)
            if target == "x86_64-linux":
                assert run(path) == (42, b"")
    print("G1d.4: 1085 CMP, 42 ARM64 branches, 16 x64 branches, limits and loop generation passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    build(parser.parse_args().output)
