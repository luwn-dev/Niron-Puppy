"""Experimental fused frontend checks; run on Linux x86-64 with binutils."""
from pathlib import Path
import random
import sys
import struct
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HEADER = b"flow main() -> u64 pure { yield "
MASK = (1 << 64) - 1

def main():
    if len(sys.argv) == 3 and sys.argv[1] == '--execute-arm':
        for app in Path(sys.argv[2]).glob('fused-arm-*'):
            app.chmod(0o755)
            assert sp.run([str(app)]).returncode == int(app.name.split('-')[-1])
        assert len(list(Path(sys.argv[2]).glob('fused-arm-*'))) == 256
        print('256 native fused ARM64 programs passed')
        return
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        obj = p / "fused.o"
        exe = p / "fused"
        sp.run(["as", "--64", "-o", str(obj), str(ROOT / "frontend/seed/fused-x86_64-linux.S")], check=True)
        assert not sp.check_output(["nm", "-u", str(obj)]).strip()
        assert "There are no relocations" in sp.check_output(["readelf", "-r", str(obj)], text=True)
        sp.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(exe)], check=True)
        exe.chmod(0o755)
        print("Fused frontend bytes:", exe.stat().st_size)
        rng = random.Random(2026)
        for _ in range(500):
            value = rng.randrange(1 << 64)
            expr = str(value).encode()
            for _ in range(rng.randrange(20)):
                n = rng.randrange(1 << 64)
                op = rng.choice([b"+", b"-"])
                expr += b" // comment\n" + op + str(n).encode()
                value = (value + (n if op == b"+" else -n)) & MASK
            source = HEADER + expr + b"; }"
            for target, machine, size, offset in (("x", 62, 137, 122), ("a", 183, 144, 136)):
                image = sp.check_output([str(exe), target], input=source)
                assert len(image) == size
                assert struct.unpack_from("<H", image, 18)[0] == machine
                assert struct.unpack_from("<Q", image, offset)[0] == value
                if target == "x":
                    app = p / "app"
                    app.write_bytes(image)
                    app.chmod(0o755)
                    assert sp.run([str(app)]).returncode == value & 255
        if len(sys.argv) == 3 and sys.argv[1] == '--output':
            out = Path(sys.argv[2])
            out.mkdir(parents=True, exist_ok=True)
            for value in range(256):
                source = HEADER + str((1 << 64)-1).encode() + b"+" + str(value+1).encode() + b"; }"
                (out / f"fused-arm-{value}").write_bytes(sp.check_output([str(exe), "a"], input=source))
        good = HEADER + b"1; }"
        for data, code in ((good+b" "*(4096-len(good)),0),(good+b" "*(4097-len(good)),3),(HEADER+b"18446744073709551616; }",2),(HEADER+b"1/2; }",2),(good+b"x",2),(b"",2)):
            for target in ("x","a"):
                r = sp.run([str(exe),target],input=data,capture_output=True)
                assert r.returncode == code
                if code:
                    assert not r.stdout
        with open("/dev/full","wb") as full:
            assert sp.run([str(exe),"x"],input=good,stdout=full).returncode == 1
        print("Fused source checks passed; ARM output inspected, not executed.")

if __name__ == "__main__":
    main()
