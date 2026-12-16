"""V2: checked operation records drive native lowering, differential oracle."""
import ctypes
import hashlib
import mmap
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, execute, materialize, hex_image, run
from test_g1d_static import manifest

V2=ROOT/"core/checked_plan/x86_64-linux"
MAX=(1<<64)-1


def encode(n,w,events,extent=None):
    if extent is None:
        extent=(n*w+7)//8
    return (struct.pack("<4Q",n,w,extent,len(events)) +
            b"".join(struct.pack("<4Q",*e) for e in events))


def reference(n,w,events,extent=None):
    if not n or not 1<=w<=64 or not events:
        return 2
    if len(events)>64 or n*w>MAX:
        return 3
    size=(n*w+7)//8
    if extent is not None and extent!=size:
        return 2
    if size>4096:
        return 3
    reach,spans=[],[]
    emitted=0
    for j,(deps,op,i,v) in enumerate(events):
        if deps>>j:
            return 2
        pred={k for k in range(j) if deps>>k&1}
        for k in list(pred):
            pred.update(reach[k])
        reach.append(pred)
        if (j==len(events)-1)!=(op==1):
            return 2
        if op==0:
            if i or v:
                return 2
            spans.append(None)
            continue
        if op not in (1,2) or i>=n or (op==1 and v) or v>=1<<w:
            return 2
        lo,hi=i*w//8,((i+1)*w+7)//8
        for k,span in enumerate(spans):
            if span is not None:
                a,b,p=span
                if (p==2 or op==2) and max(a,lo)<min(b,hi) and k not in pred:
                    return 2
        spans.append((lo,hi,op))
        emitted+=(19*w+3) if op==1 else 7*w
        if emitted>4000:
            return 3
    return 0


def check_value(tool,n,w,events,data):
    code=execute(tool,encode(n,w,events))
    assert len(code)==sum((19*w+3) if op==1 else (7*w if op==2 else 0)
                          for _,op,_,_ in events)
    expected=int.from_bytes(data,"little")
    mask=(1<<w)-1
    for _,op,i,v in events:
        if op==2:
            expected=(expected&~(mask<<(i*w)))|(v<<(i*w))
        if op==1:
            result=(expected>>(i*w))&mask
    arr=ctypes.create_string_buffer(data)
    # Test-only executable mapping. Crystal Static emits separate RX/RW.
    with mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC) as mem:
        mem.write(code)
        f=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p)(
            ctypes.addressof(ctypes.c_char.from_buffer(mem)))
        got=f(None,arr)
    assert got==result
    assert arr.raw==expected.to_bytes(len(data),"little")+b"\0"
    return code


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        seed=materialize(folder/"seed",hex_image(G/"seed/x86_64-linux.hex"))
        nas0=materialize(folder/"nas0",execute(seed,(G/"assembler/x86_64-linux.hex").read_bytes()))
        expected=execute(seed,V2.with_suffix(".hex").read_bytes())
        assert len(expected)==1030
        assert hashlib.sha256(expected).hexdigest()=="eb5b90ae76e36696f262b48a30d1fbdd9395cde36a595a5040be305dc04d17fd"
        assert execute(nas0,V2.with_suffix(".nas0").read_bytes())==expected
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(V2.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==expected
        tool=materialize(folder/"v2",expected)
        rng=random.Random(42)
        for w in range(1,65):
            for _ in range(20):
                n=rng.randrange(1,40)
                data=rng.randbytes((n*w+7)//8)
                events=[]
                for i in range(rng.randrange(0,5)):
                    events.append((1<<(i-1) if i else 0,2,rng.randrange(n),rng.getrandbits(w)))
                events.append((1<<(len(events)-1) if events else 0,1,rng.randrange(n),0))
                assert reference(n,w,events)==0
                check_value(tool,n,w,events,data)
        for n,w,e,status in (
            (8,1,[(0,2,0,1),(0,2,1,1),(3,1,1,0)],2),
            (8,1,[(0,2,0,1),(0,1,1,0)],2),
            (8,1,[(0,2,0,2),(1,1,0,0)],2),
            (8,1,[(0,1,8,0)],2),
            (8,1,[(0,1,0,1)],2),
            (8,1,[(0,2,0,1)],2),
            (8,1,[],2),
            (8,1,[(0,1,0,0)]*65,3),
            (100,64,[(1<<(i-1) if i else 0,2,i,0) for i in range(10)]+[(1<<9,1,0,0)],3),
            (32769,1,[(0,1,0,0)],3),
            (1,1,[(1,1,0,0)],2),
            (8,1,[(0,0,0,1),(1,1,0,0)],2),
        ):
            assert reference(n,w,e)==status
            assert run(tool,encode(n,w,e))==(status,b"")
        for w in range(1,65):
            for _ in range(20):
                n=8
                e=[(rng.getrandbits(j),2,rng.randrange(n),rng.getrandbits(w))
                   for j in range(rng.randrange(5))]
                e.append((rng.getrandbits(len(e)),1,rng.randrange(n),0))
                want=reference(n,w,e)
                actual,code=run(tool,encode(n,w,e))
                assert actual==want
                if want==0:
                    check_value(tool,n,w,e,rng.randbytes((n*w+7)//8))
                else:
                    assert code==b""
        check_value(tool,16,1,[(0,2,0,1),(0,2,8,1),(3,1,0,0)],b"\0\0")
        check_value(tool,8,1,[(0,2,0,1),(1,0,0,0),(2,1,0,0)],b"\0")
        check_value(tool,32768,1,[(0,2,32767,1),(1,1,32767,0)],b"\0"*4096)
        check_value(tool,100,64,[(1<<(i-1) if i else 0,2,i,MAX)
                    for i in range(6)]+[(1<<5,1,5,0)],b"\0"*800)
        # 64 events, with the highest legal predecessor bit.
        check_value(tool,1,1,[(0,2,0,1)]+[(1<<i,0,0,0) for i in range(62)]
                    +[(1<<62,1,0,0)],b"\0")
        good=encode(3,6,[(0,2,1,42),(1,1,1,0)])
        for end in range(len(good)):
            assert run(tool,good[:end])==(2,b"")
        assert run(tool,good+b"\0")==(2,b"")
        assert run(tool,encode(3,6,[(0,1,1,0)],extent=2))==(2,b"")
        assert run(tool,encode(MAX,2,[(0,1,1,0)],extent=0))==(3,b"")
        code=check_value(tool,3,6,[(0,2,1,42),(1,1,1,0)],b"\0"*3)
        assert execute(tool,good)==code
        static=materialize(folder/"static",execute(seed,(ROOT/"crystal/static/x86_64-linux.hex").read_bytes()))
        app=materialize(folder/"app",execute(static,manifest(b"x",code,b"\0",b"\0"*3,0)))
        assert run(app)==(42,b"")
    print("V2: bootstrap, audit, 1280 full-value plans, 1280 random graph checks, native ELF and rejection passed")


if __name__=="__main__":
    main()
