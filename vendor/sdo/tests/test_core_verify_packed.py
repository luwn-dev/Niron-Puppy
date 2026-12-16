"""V1 packed-byte conflicts: native bootstrap and independent set-based oracle."""
import hashlib
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, execute, materialize, hex_image, run

MAX = (1 << 64) - 1
V1 = ROOT / "core/verify_packed/x86_64-linux"


def encode(n,w,events,extent=None):
    if extent is None:
        extent=(n*w+7)//8
    return (struct.pack("<4Q",n,w,extent,len(events)) +
            b"".join(struct.pack("<4Q",*e) for e in events))


def reference(n,w,events,extent=None):
    if not n or not 1<=w<=64:
        return 2
    if len(events)>64 or n*w>MAX:
        return 3
    if extent is not None and extent!=(n*w+7)//8:
        return 2
    closure,spans=[],[]
    for i,(mask,op,start,count) in enumerate(events):
        if mask>>i:
            return 2
        reach={j for j in range(i) if mask>>j&1}
        for j in list(reach):
            reach.update(closure[j])
        closure.append(reach)
        if op==0:
            if start or count:
                return 2
            spans.append(None)
            continue
        if op not in (1,2) or not count or start+count>n:
            return 2
        lo,hi=start*w//8,((start+count)*w+7)//8
        for j,s in enumerate(spans):
            if s is not None:
                a,b,p=s
                if (p==2 or op==2) and max(a,lo)<min(b,hi) and j not in reach:
                    return 2
        spans.append((lo,hi,op))
    return 0


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        seed=materialize(folder/"seed",hex_image(G/"seed/x86_64-linux.hex"))
        nas0=materialize(folder/"nas0",execute(seed,(G/"assembler/x86_64-linux.hex").read_bytes()))
        expected=execute(seed,V1.with_suffix(".hex").read_bytes())
        assert len(expected)==630
        assert hashlib.sha256(expected).hexdigest()=="57d556c508ff3d9caf1c6b87cd89e4f9e5aac5cb514c2417fd66f9333a694fd9"
        assert execute(nas0,V1.with_suffix(".nas0").read_bytes())==expected
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(V1.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==expected
        tool=materialize(folder/"verify",expected)

        def check(n,w,e,extent=None,status=None):
            want=reference(n,w,e,extent)
            if status is not None:
                assert want==status
            assert run(tool,encode(n,w,e,extent))==(want,b""),(n,w,e,want)

        for n,w,e,status in (
            (8,1,[(0,2,0,1),(0,2,1,1)],2),
            (8,1,[(0,2,0,1),(1,2,1,1)],0),
            (16,1,[(0,2,0,8),(0,2,8,8)],0),
            (8,1,[(0,1,0,1),(0,1,1,1)],0),
            (8,1,[(0,1,0,1),(0,2,1,1)],2),
            (8,1,[(0,2,0,1),(1,0,0,0),(2,2,1,1)],0),
            (MAX,1,[(0,2,MAX-1,1)],0),
            (64,8,[(0,2,i,1) for i in range(64)],0),
            (64,8,[(0,2,i,1) for i in range(63)]+[(0,2,0,1)],2),
            (64,8,[(0,2,i,1) for i in range(63)]+[(1,2,0,1)],0),
            (8,1,[(1,2,0,1)],2),
            (8,1,[(0,3,0,1)],2),
            (8,1,[(0,2,MAX,2)],2),
            (8,1,[(0,2,7,2)],2),
            (8,1,[(0,1,1,0)],2),
            (8,1,[(0,0,1,0)],2),
            (8,1,[(0,0,0,0)]*65,3),
            (0,1,[],2),(1,0,[],2),(1,65,[],2),(1,1,[],0),
        ):
            check(n,w,e,status=status)
        check(MAX,2,[],extent=0,status=3)
        check(3,3,[],extent=1,status=2)
        good=encode(8,1,[(0,2,0,1),(1,2,1,1)])
        for end in range(len(good)):
            assert run(tool,good[:end])==(2,b"")
        assert run(tool,good+b"\0")==(2,b"")
        rng=random.Random(2026)
        for w in range(1,65):
            for _ in range(100):
                n=rng.randrange(1,130)
                events=[]
                for j in range(rng.randrange(1,15)):
                    start=rng.randrange(n)
                    count=rng.randrange(1,n-start+1)
                    op=rng.randrange(3)
                    events.append((rng.getrandbits(j),op,start if op else 0,count if op else 0))
                check(n,w,events)
            # Ordered overlapping writes always safe in this model; distinct
            # logical spans may nevertheless share a byte when unordered.
            check(128,w,[(0,2,0,64),(1,2,1,63)],status=0)
            check(128,w,[(0,2,0,64),(0,1,1,63)],status=2)
            # Exchange independent operations: numbering is not logical time.
            check(128,w,[(0,2,0,64),(0,2,64,64)],status=0)
            check(128,w,[(0,2,64,64),(0,2,0,64)],status=0)
        print("V1: bootstrap, audit, 6400 random graphs and packed-byte conflict boundaries passed")


if __name__=="__main__":
    main()
