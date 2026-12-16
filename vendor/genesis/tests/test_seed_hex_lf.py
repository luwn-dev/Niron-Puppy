#!/usr/bin/env python3
"""Independent HEX+LF oracle, optional comparative full-profile benchmark."""
import argparse
import pathlib
import random
import statistics
import subprocess
import time

def oracle(data):
    out = bytearray()
    pending = None
    for b in data:
        if b == 10:
            continue
        if 48 <= b <= 57:
            n = b - 48
        elif 65 <= b <= 70:
            n = b - 55
        elif 97 <= b <= 102:
            n = b - 87
        else:
            return 2, bytes(out)
        if pending is None:
            pending = n
        else:
            out.append(pending * 16 + n)
            pending = None
    return (0 if pending is None else 2), bytes(out)

def run(exe, data):
    p = subprocess.run([str(exe.resolve())], input=data, capture_output=True)
    return p.returncode, p.stdout

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("seed", type=pathlib.Path)
    parser.add_argument("--benchmark", nargs="+", type=pathlib.Path)
    args = parser.parse_args()
    rng = random.Random(42)
    inputs = [b"", b"\n", b"a", b"\n0\nF\n", bytes(range(256)).hex().encode()]
    inputs += [p + bytes([b]) + s for b in range(256)
               for p, s in [(b"", b""), (b"f", b"0"), (b"42", b"ab"), (b"\n", b"\n")]]
    inputs += [bytes(rng.choice(b"0123456789ABCDEFabcdef\n") for _ in range(n))
               for n in range(128)]
    inputs += [b"01" * n + tail for n in (4095, 4096, 4097, 65536) for tail in (b"", b"a", b"z")]
    inputs.append(args.seed.read_bytes().hex().encode() + b"\n")
    for data in inputs:
        assert run(args.seed, data) == oracle(data), data[:80]
    assert run(args.seed, args.seed.read_bytes().hex().encode()) == (0, args.seed.read_bytes())
    with open("/dev/full", "wb") as fd:
        assert subprocess.run([str(args.seed.resolve())], input=b"ab", stdout=fd).returncode == 1
    print(f"PASS {len(inputs)} oracle cases + self reproduction + write error")
    if args.benchmark:
        for profile in args.benchmark:
            for n in (65536, 1048576):
                raw = bytes(range(256)) * (n // 256)
                data = raw.hex().encode()
                times = []
                for _ in range(3):
                    t = time.perf_counter()
                    assert run(profile, data) == (0, raw)
                    times.append(time.perf_counter() - t)
                med = statistics.median(times)
                print(f"{profile.name}: {n} output bytes, {med*1000:.3f} ms, {len(data)/med/1e6:.2f} MB/s input")
if __name__ == "__main__":
    main()
