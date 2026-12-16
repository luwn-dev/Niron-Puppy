"""File-I/O benchmark; optional external competitors, no production dependency."""
import argparse
from pathlib import Path
import random
import shutil
import statistics
import subprocess as sp
import tempfile
import time

from test_seed import ROOT
from test_g1c import materialize


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage0", type=Path)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    rng = random.Random(812)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        tools = {}
        for name, directory in (("minimal", "seed"), ("fast", "fast"), ("simd", "simd")):
            tools[name] = [str(materialize(folder/name, bytes.fromhex(
                (ROOT/"genesis"/directory/"x86_64-linux.hex").read_text())))]
        src, dst = folder/"input", folder/"output"
        for n in (16384, 1048576):
            raw = rng.randbytes(n)
            for form in ("dense", "formatted"):
                src.write_bytes(raw.hex().upper().encode() if form == "dense" else
                    b"".join(b" ".join(f"{v:02x}".encode() for v in raw[i:i+32]) +
                             b" # bytes\n" for i in range(0,n,32)))
                cmds = tools.copy()
                if args.stage0:
                    cmds["stage0"] = [str(args.stage0.resolve()), str(src), str(dst)]
                if form == "dense" and shutil.which("basenc"):
                    cmds["basenc"] = ["basenc", "--base16", "-d"]
                for name, cmd in cmds.items():
                    times = []
                    for _ in range(args.repeats):
                        if dst.exists():
                            dst.unlink()
                        with src.open("rb") as inp, (folder/"dummy" if name=="stage0" else dst).open("wb") as out:
                            start = time.perf_counter()
                            sp.run(cmd, stdin=inp, stdout=out, check=True, timeout=60)
                            times.append(time.perf_counter()-start)
                        assert dst.read_bytes() == raw
                    print(n, form, name, round(statistics.median(times)*1000,3), "ms", flush=True)


if __name__ == "__main__":
    main()
