"""Verify native G1a through G0; Python is an independent test harness."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
G0 = ROOT / "genesis" / "seed"
G1 = ROOT / "genesis" / "assembler"


def run(path, data):
    p = subprocess.run([str(path)], input=data, capture_output=True, timeout=15)
    return p.returncode, p.stdout


def main():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        seed = folder / "seed"
        seed.write_bytes(bytes.fromhex((G0 / "x86_64-linux.hex").read_text()))
        seed.chmod(0o755)
        source_hex = (G1 / "x86_64-linux.hex").read_bytes()
        expected = bytes.fromhex(source_hex.decode("ascii"))
        assert len(expected) == 827
        assert run(seed, source_hex) == (0, expected)
        assembler = folder / "nas0"
        assembler.write_bytes(expected)
        assembler.chmod(0o755)
        source = (G1 / "x86_64-linux.nas0").read_bytes()
        assert source.count(b"!") + source.count(b"%") == 72
        current = assembler
        for generation in range(1, 4):
            code, actual = run(current, source)
            first_diff = next((i for i, (x, y) in enumerate(zip(actual, expected)) if x != y), None)
            assert (code, actual) == (0, expected), (generation, code, len(actual), first_diff)
            current = folder / f"nas{generation}"
            current.write_bytes(actual)
            current.chmod(0o755)
        cases = [
            (b"", 0, b""),
            (b"@00 ^01 00000000 @01 ~00", 0, bytes.fromhex("02000014 00000000 feffff97")),
            (b"@00 ^00", 0, bytes.fromhex("00000014")),
            (b"^ff", 2, b""),
            (b"00 ^00 @00", 2, b""),
            (b"^00 00 @00", 2, b""),
            (b"@01 EB !02 AA @02 E9 %01 &02", 0, bytes.fromhex("eb01aae9f8ffffff03000000")),
            (b"@01 @01", 2, b""),
            (b"%ff", 2, b""),
            (b"&ff", 2, b""),
            (b"!01 " + b"00 " * 128 + b"@01", 2, b""),
            (b"!01 " + b"00 " * 127 + b"@01", 0, b"\x7f" + b"\0" * 127),
            (b"@01 " + b"00 " * 127 + b"!01", 0, b"\0" * 127 + b"\x80"),
            (b"00 " * 21845, 0, b"\0" * 21845),
            (b" " * 65536, 0, b""),
            (b" " * 65537, 3, b""),
            (b"@01" + b"%01" * 16384, 0, b"".join((-4 * (i + 1)).to_bytes(4, "little", signed=True) for i in range(16384))),
            (b"@01" + b"%01" * 16385, 3, b""),
            (b"0", 2, b""),
            (b"0g", 2, b""),
            (b"# hi", 0, b""),
        ]
        for data, code, output in cases:
            assert run(current, data) == (code, output), data[:40]
    print("G1a: native bootstrap, relocations and bounds passed")


if __name__ == "__main__":
    main()
