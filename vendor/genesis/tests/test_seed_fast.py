"""Independent regression and optional benchmark of strict buffered G0."""
import hashlib
from pathlib import Path
import random
import statistics
import subprocess as sp
import sys
import tempfile
import time

from test_seed import ROOT, images, reference
from test_g1c import execute, materialize, run

FAST = ROOT / "genesis/fast/x86_64-linux"


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        raw = images()
        seed = materialize(folder/"seed", raw["x86_64-linux"])
        binary = execute(seed, FAST.with_suffix(".hex").read_bytes())
        assert len(binary) == 319
        assert hashlib.sha256(binary).hexdigest() == "7432a2cc718c5a24b08b5b8117c1cbda2a6a31ebcf2dcfbdb1b376179fd1ada2"
        nas0 = materialize(folder/"nas0", execute(seed, (ROOT/"genesis/assembler/x86_64-linux.hex").read_bytes()))
        assert execute(nas0, FAST.with_suffix(".nas0").read_bytes()) == binary
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(FAST.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes() == binary
        fast = materialize(folder/"fast",binary)
        rng = random.Random(42)
        cases = [p+bytes([b]) for p in (b"",b"0",b"#",b"01 ",b"0 # hi\n") for b in range(256)]
        cases += [bytes(rng.choices(b"0123456789ABCDEFabcdef# \r\n\t;Z", k=rng.randrange(128))) for _ in range(1000)]
        cases += [b" "*n+s for n in (0,1,4094,4095,4096,4097,8191,8192)
                  for s in (b"0a",b"0 #a\n1",b"01Z",b"0",b"#"+b"x"*5000+b"\n12",b"ff"*5000)]
        cases += [b"",bytes(range(256)).hex().encode(),raw["x86_64-linux"].hex().encode(),
                  binary.hex().encode(),b"0123"*65536]
        for data in cases:
            want = reference(data)
            assert run(seed,data) == want
            assert run(fast,data) == want
        # Test all canonical images, not merely the new decoder itself.
        for path in ROOT.rglob("*.hex"):
            if path.name in ("x86_64-linux.hex","aarch64-linux.hex","x86_64-windows.hex"):
                data = path.read_bytes()
                assert execute(seed,data) == execute(fast,data)
        assert execute(fast, FAST.with_suffix(".hex").read_bytes()) == binary
        for path in (seed,fast):
            with open("/dev/full","wb") as full:
                assert sp.run([str(path)],input=b"12"*4096,stdout=full).returncode == 1
            # Closed stdin gives EBADF instead of a successful EOF.
            def close_stdin():
                import os
                os.close(0)
            assert sp.run([str(path)],capture_output=True,preexec_fn=close_stdin).returncode == 1
        print("G0 Fast:",len(cases),"differential cases; native reproduction, all images, I/O errors passed")
        if "--benchmark" in sys.argv:
            for n,repeats in ((16384,9),(1048576,5)):
                data = b"c3"*n
                for path in (seed,fast):
                    times=[]
                    for _ in range(repeats):
                        t=time.perf_counter()
                        assert run(path,data) == (0,b"\xc3"*n)
                        times.append(time.perf_counter()-t)
                    print(n,path.name,statistics.median(times)*1000,"ms")


if __name__ == "__main__":
    main()
