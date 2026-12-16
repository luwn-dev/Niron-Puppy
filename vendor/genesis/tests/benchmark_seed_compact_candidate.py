"""Matched process-plus-I/O timings; no competitor or runtime dependency."""
from pathlib import Path
import random
import statistics
import subprocess as sp
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
def main():
    variants={"G0": "genesis/seed/x86_64-linux.hex",
              "candidate": "genesis/seed/experimental/x86_64-linux.hex",
              "Fast": "genesis/fast/x86_64-linux.hex",
              "SIMD": "genesis/simd/x86_64-linux.hex"}
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        paths={}
        for name,src in variants.items():
            path=tmp/name
            path.write_bytes(bytes.fromhex((ROOT/src).read_text()))
            path.chmod(0o755)
            paths[name]=path
        for n in (16*1024,256*1024,1024*1024):
            data=random.Random(n).randbytes(n)
            wire=data.hex().encode()
            times={name:[] for name in paths}
            for run in range(5):
                for name in (list(paths) if run%2==0 else list(paths)[::-1]):
                    start=time.perf_counter()
                    r=sp.run([str(paths[name])],input=wire,capture_output=True,check=True)
                    times[name].append((time.perf_counter()-start)*1000)
                    assert r.stdout==data
            print(n,{name:round(statistics.median(t),3) for name,t in times.items()})
if __name__=="__main__":
    main()
