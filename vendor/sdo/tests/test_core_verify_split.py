"""V4 structured ownership: independent set oracle and reproducible native image."""
import hashlib
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, execute, materialize, hex_image, run

MAX = (1 << 64) - 1
V4 = ROOT / "core/verify_split/x86_64-linux"


def encode(n, w, ds, ops, extent=None):
    if extent is None:
        extent = (n*w+7)//8
    return (struct.pack("<4Q", n, w, len(ds), extent)
            + b"".join(struct.pack("<3Q", *d) for d in ds)
            + b"".join(struct.pack("<4Q", *e) for e in ops))


def reference(n, w, ds, ops, extent=None):
    if not n or not 1 <= w <= 64 or not ds:
        return 2
    if len(ds)>64 or n*w>MAX:
        return 3
    if extent is not None and extent != (n*w+7)//8:
        return 2
    if ds[0] != (0,0,n):
        return 2
    for j,(p,s,k) in enumerate(ds[1:],1):
        if p>=j:
            return 2
        _,a,b=ds[p]
        if not 0<k<b or s<a or s+k>a+b:
            return 2
    active,stack=set(),[]
    for op,a,b,c in ops:
        if op in (1,2,6,7,8) and (a or b or c):
            return 2
        if op==1:
            if active:
                return 2
            active={0}
        elif op==2:
            if active!={0}:
                return 2
            active=set()
        elif op in (3,4):
            if max(a,b,c)>=len(ds) or len({a,b,c})!=3:
                return 2
            _,s,k=ds[a]
            l,x,y=ds[b]
            r,z,t=ds[c]
            if l!=a or r!=a or s!=x or x+y!=z or y+t!=k or z*w%8:
                return 2
            src,dst=({a},{b,c}) if op==3 else ({b,c},{a})
            if not src<=active or dst&active:
                return 2
            active=(active-src)|dst
        elif op==5:
            if a not in active or not c or b+c>ds[a][2]:
                return 2
        elif op==6:
            if len(stack)==64:
                return 3
            stack.append((active.copy(),None))
        elif op==7:
            if not stack or stack[-1][1] is not None:
                return 2
            entry,_=stack[-1]
            stack[-1]=(entry,active.copy())
            active=entry.copy()
        elif op==8:
            if not stack or stack[-1][1] is None or stack[-1][1]!=active:
                return 2
            stack.pop()
        else:
            return 2
    return 2 if active or stack else 0


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        seed=materialize(folder/"seed",hex_image(G/"seed/x86_64-linux.hex"))
        nas0=materialize(folder/"nas0",execute(seed,(G/"assembler/x86_64-linux.hex").read_bytes()))
        expected=execute(seed,V4.with_suffix(".hex").read_bytes())
        assert len(expected)==1169
        assert hashlib.sha256(expected).hexdigest()=="f5f0a347cea0193b06fe4b0bf57ff32bef1ac21c6a4cf33b38c99bc03281e645"
        assert execute(nas0,V4.with_suffix(".nas0").read_bytes())==expected
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(V4.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==expected
        tool=materialize(folder/"v4",expected)

        def check(n,w,ds,ops,extent=None,status=None):
            want=reference(n,w,ds,ops,extent)
            if status is not None:
                assert want==status
            assert run(tool,encode(n,w,ds,ops,extent))==(want,b""),(n,w,ds,ops,want)

        rng=random.Random(42)
        ac,rl,br,el,jn=(1,0,0,0),(2,0,0,0),(6,0,0,0),(7,0,0,0),(8,0,0,0)
        split,merge=(3,0,1,2),(4,0,1,2)
        for w in range(1,65):
            ds=[(0,0,32),(0,0,16),(0,16,16),(1,0,8),(1,8,8),(2,16,8),(2,24,8)]
            for _ in range(25):
                ops=[ac,br,split,(3,1,3,4),(5,3,rng.randrange(8),1),
                     (4,1,3,4),merge,el,split,(3,2,5,6),
                     (5,6,rng.randrange(8),1),(4,2,5,6),merge,jn,rl]
                check(32,w,ds,ops,status=0)
                for _ in range(2):
                    bad=ops.copy()
                    i=rng.randrange(len(bad))
                    e=list(bad[i])
                    e[rng.randrange(4)]=rng.randrange(10)
                    bad[i]=tuple(e)
                    check(32,w,ds,bad)
                arbitrary=[(rng.randrange(10),rng.randrange(7),rng.randrange(7),rng.randrange(9))
                           for _ in range(rng.randrange(12))]
                check(32,w,ds,arbitrary)
        ds=[(0,0,16),(0,0,8),(0,8,8)]
        for ops,status in (
            ([ac,split,merge,rl],0),
            ([ac,br,split,el,jn,merge,rl],2),
            ([ac,br,split,el,split,jn,merge,rl],0),
            ([ac,split,(5,0,0,1),merge,rl],2),
            ([ac,split,(5,1,8,1),merge,rl],2),
            ([ac,split,(5,1,MAX,2),merge,rl],2),
            ([ac,split,rl],2),
            ([ac,split,split,merge,rl],2),
            ([ac,split,(4,0,2,1),rl],2),
            ([ac,br,el,el,jn,rl],2),
            ([ac,br,jn,rl],2),
            ([ac,br,el,jn,rl],0),
            ([br]*64+[el,jn]*64,0),
            ([br]*65,3),
            ([ac,br,br,split,el,split,jn,el,split,jn,merge,rl],0),
        ):
            check(16,1,ds,ops,status=status)
        check(16,1,[(0,0,16),(0,0,7),(0,7,9)],[ac,split,merge,rl],status=2)
        check(16,1,[(0,0,16),(0,0,8),(0,9,7)],[ac,split,merge,rl],status=2)
        check(16,1,[(0,0,16),(0,0,8),(0,7,9)],[ac,split,merge,rl],status=2)
        check(16,1,[(0,0,16),(1,0,8)],[],status=2)
        check(16,1,ds,[],extent=1,status=2)
        check(MAX,1,[(0,0,MAX)],[ac,(5,0,MAX-1,1),rl],status=0)
        check(MAX,2,[(0,0,MAX)],[],extent=0,status=3)
        check(64,8,[(0,0,64)]+[(0,i,1) for i in range(62)]+[(0,1,63)],
              [ac,(3,0,1,63),(5,63,62,1),(4,0,1,63),rl],status=0)
        check(65,8,[(0,0,65)]+[(0,i,1) for i in range(64)],[],status=3)
        good=encode(16,1,ds,[ac,split,merge,rl])
        prefix=32+len(ds)*24
        for i in range(len(good)):
            assert run(tool,good[:i])==(0 if i==prefix else 2,b""),i
        assert run(tool,good+b"x")==(2,b"")
    print("V4: native bootstrap, audit, 6400 differential cases and split/merge branch boundaries passed")


if __name__=="__main__":
    main()
