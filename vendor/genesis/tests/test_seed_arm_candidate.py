"""Experimental native ARM64 seed audit; no canonical trust-pin change."""
from pathlib import Path
import hashlib
import random
import subprocess as sp
import tempfile
import statistics
import time

from test_seed import ROOT, images, reference

def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        src=ROOT/"genesis/seed/experimental/aarch64-linux.S"
        sp.run(["as","-o",str(tmp/"audit.o"),str(src)],check=True)
        assert not sp.check_output(["nm","-u",str(tmp/"audit.o")]).strip()
        candidate=tmp/"candidate"
        sp.run(["objcopy","-O","binary","-j",".text",str(tmp/"audit.o"),str(candidate)],check=True)
        raw=candidate.read_bytes()
        assert len(raw) == 344, len(raw)
        assert raw == bytes.fromhex(src.with_suffix(".hex").read_text())
        assert hashlib.sha256(raw).hexdigest()=="59be77c1bde771326f148e21ffa312db393dbb77e6f55c85c96d0a6776b827ea"
        current=tmp/"current"
        current.write_bytes(images()["aarch64-linux"])
        for path in (current,candidate): path.chmod(0o755)
        def check(data):
            expected=reference(data)
            for path in (current,candidate):
                r=sp.run([str(path)],input=data,capture_output=True,timeout=15)
                assert (r.returncode,r.stdout)==expected,(path,data[:32],r.returncode)
        check(b"")
        for i in range(256):
            for prefix in (b"",b"0",b"#",b"01 ",b"0 # hi\n"):
                check(prefix+bytes([i]))
        rng=random.Random(42)
        for _ in range(1000):
            check(bytes(rng.choices(b"0123456789ABCDEFabcdef# \r\n\t;Z",k=rng.randrange(128))))
        check(b"#"+b"x"*100000+b"\n12")
        check(b"ff "*10000)
        for image in (*images().values(),raw):
            check(image.hex().encode())
        for path in (current,candidate):
            with open("/dev/full","wb") as full:
                assert sp.run([str(path)],input=b"12",stdout=full).returncode==1
        clone=tmp/"clone"
        clone.write_bytes(sp.check_output([str(candidate)],input=raw.hex().encode()))
        assert clone.read_bytes()==raw
        clone.chmod(0o755)
        assert sp.run([str(clone)],input=b"",check=True).returncode==0
        print("ARM_CANDIDATE",len(raw),hashlib.sha256(raw).hexdigest())
        # Matched median; includes startup and pipe I/O, not isolated decoder cost.
        for n in (16*1024,256*1024):
            data=random.Random(n).randbytes(n)
            wire=data.hex().encode()
            times={p:[] for p in (current,candidate)}
            for run in range(5):
                for path in ((current,candidate) if run%2==0 else (candidate,current)):
                    t=time.perf_counter()
                    r=sp.run([str(path)],input=wire,capture_output=True,check=True)
                    times[path].append((time.perf_counter()-t)*1000)
                    assert r.stdout==data
            print("ARM_BENCH", n, "current_ms",round(statistics.median(times[current]),3),
                  "candidate_ms",round(statistics.median(times[candidate]),3))
if __name__=="__main__":
    main()
