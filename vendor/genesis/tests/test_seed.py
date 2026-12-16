"""External verification only; Python is not a Genesis dependency."""
import hashlib
import pathlib
import random
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
SEEDS = ROOT / "genesis" / "seed"
EXPECTED = {
    "x86_64-linux": (250, "eb9f177e2a6cfb67a8fa728291050bd6f4af5752e5b7b0951b7e22ffc417efaf"),
    "aarch64-linux": (376, "f43507934d4a7772cc5f7ba89eb0f0c8ee656b2ea036c549052a7f0126841395"),
    "x86_64-windows": (1536, "6093b2c2663feab20c26243a669e361c95228d3014b308665266382216085c20"),
}


def images():
    result = {}
    for target, (size, digest) in EXPECTED.items():
        raw = bytes.fromhex((SEEDS / (target + ".hex")).read_text(encoding="ascii"))
        assert len(raw) == size, target
        assert hashlib.sha256(raw).hexdigest() == digest, target
        result[target] = raw
    return result


def reference(data):
    out = bytearray()
    hi = None
    comment = False
    for byte in data:
        if comment:
            if byte == 10:
                comment = False
            continue
        if byte == 35:
            comment = True
        elif byte in b" \t\n\v\f\r":
            continue
        elif byte in b"0123456789abcdefABCDEF":
            digit = int(chr(byte), 16)
            if hi is None:
                hi = digit
            else:
                out.append(hi * 16 + digit)
                hi = None
        else:
            return 2, bytes(out)
    return (2 if hi is not None else 0), bytes(out)


def main():
    target = sys.argv[1]
    raw = images()
    if target == "--hashes":
        print("All seed hashes verified")
        return
    with tempfile.TemporaryDirectory() as directory:
        path = pathlib.Path(directory) / ("seed.exe" if target.endswith("windows") else "seed")
        path.write_bytes(raw[target])
        path.chmod(0o755)

        def check(data, code, output):
            proc = subprocess.run([str(path)], input=data, capture_output=True, timeout=15)
            assert (proc.returncode, proc.stdout) == (code, output), (data[:32], proc.returncode, proc.stdout[:32])

        check(b"", 0, b"")
        check(b"aB 12 # comment\r\n00 FF", 0, b"\xab\x12\x00\xff")
        check(b"0 # comment\n1", 0, b"\x01")
        check(b"# comment at EOF", 0, b"")
        check(b"ff 0", 2, b"\xff")
        check(b"0g", 2, b"")
        check(bytes(range(256)).hex().encode(), 0, bytes(range(256)))
        for byte in range(256):
            check(bytes([byte]), 0 if byte in b" \t\n\v\f\r#" else 2, b"")
        if target == "x86_64-linux":
            for byte in range(256):
                for prefix in (b"", b"0", b"#", b"01 ", b"0 # hi\n"):
                    data = prefix + bytes([byte])
                    check(data, *reference(data))
            rng = random.Random(42)
            for _ in range(1000):
                data = bytes(rng.choices(b"0123456789ABCDEFabcdef# \r\n\t;Z", k=rng.randrange(128)))
                check(data, *reference(data))
            for data in (b"#"+b"x"*100000+b"\n12", b"ff "*10000):
                check(data, *reference(data))
            with open("/dev/full", "wb") as full:
                proc = subprocess.run([str(path)], input=b"12", stdout=full, timeout=15)
                assert proc.returncode == 1
            proc = subprocess.run([str(path)], stdin=subprocess.DEVNULL, capture_output=True, timeout=15)
            assert (proc.returncode, proc.stdout) == (0, b"")
        for other, image in raw.items():
            check((SEEDS / (other + ".hex")).read_bytes(), 0, image)
        clone = path.with_name("clone" + path.suffix)
        with clone.open("wb") as stream:
            subprocess.run([str(path)], input=raw[target].hex().encode(), stdout=stream, check=True, timeout=15)
        clone.chmod(0o755)
        assert clone.read_bytes() == raw[target]
        subprocess.run([str(clone)], input=b"", check=True, timeout=15)
    print(f"G0 passed: {target}")


if __name__ == "__main__":
    main()
