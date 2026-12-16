"""Independent audit of experimental G0; no change to the trusted seed."""
import hashlib
from pathlib import Path
import random
import subprocess as sp
import tempfile

from test_seed import ROOT, reference, images

SRC = ROOT / "genesis/seed/experimental/x86_64-linux"

def main():
    raw = bytes.fromhex(SRC.with_suffix(".hex").read_text())
    assert len(raw) == 242
    assert hashlib.sha256(raw).hexdigest() == "2f2484bde71ca3177871113c52011bd04924498a743ab60eb006954e08dcf7b1"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        sp.run(["as", "--64", "-o", str(tmp / "audit.o"), str(SRC.with_suffix(".S"))], check=True)
        sp.run(["objcopy", "-O", "binary", "-j", ".text", str(tmp / "audit.o"), str(tmp / "audit")], check=True)
        assert (tmp / "audit").read_bytes() == raw
        paths = []
        for name, image in (("current", images()["x86_64-linux"]), ("candidate", raw)):
            path = tmp / name
            path.write_bytes(image)
            path.chmod(0o755)
            paths.append(path)
        def check(data):
            expected = reference(data)
            for path in paths:
                r = sp.run([str(path)], input=data, capture_output=True, timeout=15)
                assert (r.returncode, r.stdout) == expected, (path, data[:32], r.returncode)
        check(b"")
        for i in range(256):
            for prefix in (b"", b"0", b"#", b"01 ", b"0 # hi\n"):
                check(prefix + bytes([i]))
        rng = random.Random(42)
        for _ in range(1000):
            check(bytes(rng.choices(b"0123456789ABCDEFabcdef# \r\n\t;Z", k=rng.randrange(128))))
        check(b"#" + b"x"*100000 + b"\n12")
        check(b"ff "*10000)
        check(bytes(range(256)).hex().encode())
        for image in (*images().values(),raw):
            check(image.hex().encode())
        for path in paths:
            with open("/dev/full", "wb") as full:
                assert sp.run([str(path)], input=b"12", stdout=full, timeout=15).returncode == 1
            r = sp.run([str(path)], stdin=sp.DEVNULL, capture_output=True, timeout=15)
            assert (r.returncode,r.stdout) == (0,b"")
        clone = tmp / "clone"
        clone.write_bytes(sp.check_output([str(paths[1])], input=raw.hex().encode()))
        assert clone.read_bytes() == raw
        clone.chmod(0o755)
        assert sp.run([str(clone)], input=b"", check=True).returncode == 0
    print("G0 compact candidate: independent assembly, exact grammar, native self reproduction passed")

if __name__ == "__main__":
    main()
