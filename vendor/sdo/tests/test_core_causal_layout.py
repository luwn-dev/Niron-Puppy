"""V6: independent first-fit/causal oracle and native V5 composition."""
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

V6=ROOT/"core/causal_layout/x86_64-linux"
V5=ROOT/"core/checked_alias/x86_64-linux"


def encode(budget,ds,es):
    return (struct.pack("<3Q",budget,len(ds),len(es))
            +b"".join(struct.pack("<3Q",*d) for d in ds)
            +b"".join(struct.pack("<6Q",*e) for e in es))


def check(tool,lower,ds,es,budget=4096):
    out=execute(tool,encode(budget,ds,es))
    extent,n,k=struct.unpack_from("<3Q",out)
    assert (n,k)==(len(ds),len(es))
    offsets=[]
    closure=[]
    acq,rel={},{}
    result=None
    for i,(deps,op,d,t,x,v) in enumerate(es):
        reach={j for j in range(i) if deps>>j&1}
        for j in list(reach):
            reach.update(closure[j])
        closure.append(reach)
        if op==3:
            acq[d-1]=i
        if op==4:
            rel[d-1]=i
        if op==1:
            result=next(e[5] for e in es[:i][::-1]
                        if e[1]==2 and e[2]==d and e[4]==x)
    for i,(n,w,a) in enumerate(ds):
        off,nn,ww=struct.unpack_from("<3Q",out,24+i*24)
        assert (nn,ww)==(n,w) and off%a==0
        size=(n*w+7)//8
        assert off+size<=extent<=budget
        def compatible(j):
            return rel[i] in closure[acq[j]] or rel[j] in closure[acq[i]]
        for j,(o,s) in enumerate(offsets):
            if max(o,off)<min(o+s,off+size):
                assert compatible(j)
        expected=next(o for o in range(0,budget-size+1,a)
                      if all(compatible(j) or o+size<=oo or oo+ss<=o
                             for j,(oo,ss) in enumerate(offsets)))
        assert off==expected
        offsets.append((off,size))
    assert extent==max(o+s for o,s in offsets)
    assert out[24+24*len(ds):]==encode(budget,ds,es)[24+24*len(ds):]
    code=execute(lower,out)
    for byte in (0,165):
        arr=ctypes.create_string_buffer(bytes([byte])*extent)
        with mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC) as mem:
            mem.write(code)
            f=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_void_p)(
                ctypes.addressof(ctypes.c_char.from_buffer(mem)))
            assert f(None,arr)==result
    return extent,code


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        seed=materialize(folder/"seed",hex_image(G/"seed/x86_64-linux.hex"))
        nas0=materialize(folder/"nas0",execute(seed,(G/"assembler/x86_64-linux.hex").read_bytes()))
        expected=execute(seed,V6.with_suffix(".hex").read_bytes())
        assert len(expected)==1219
        assert hashlib.sha256(expected).hexdigest()=="38bed0c5c68f9c2d12068accdaca43f5129c0e9e59c68f2a20a1734d2820e7c2"
        assert execute(nas0,V6.with_suffix(".nas0").read_bytes())==expected
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(V6.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==expected
        tool=materialize(folder/"plan",expected)
        lower=materialize(folder/"v5",execute(seed,V5.with_suffix(".hex").read_bytes()))
        rng=random.Random(42)
        for w in range(1,65):
            for _ in range(10):
                ds=[(rng.randrange(1,32),w,1<<rng.randrange(5)) for _ in range(3)]
                x=rng.randrange(ds[1][0])
                v=rng.getrandbits(w)
                es=[(0,3,1,0,0,0),(0,3,3,0,0,0),(1,4,1,0,0,0),
                    (4,3,2,0,0,0),(8,2,2,2,x,v),(16,1,2,2,x,0),
                    (32,4,2,0,0,0),(2,4,3,0,0,0)]
                check(tool,lower,ds,es)
                bad=es.copy()
                bad[4]=(8,2,2,1,x,v)
                assert run(tool,encode(4096,ds,bad))==(2,b"")
                bad=es.copy()
                bad[4]=(8,0,0,0,0,0)
                assert run(tool,encode(4096,ds,bad))==(2,b"")
                independent=es.copy()
                independent[3]=(0,3,2,0,0,0)
                extent,_=check(tool,lower,ds,independent)
                assert extent>=sum((n*w+7)//8 for n,w,a in ds)
        ds=[(4096,8,1),(4096,8,1)]
        es=[(0,3,1,0,0,0),(1,4,1,0,0,0),(2,3,2,0,0,0),
            (4,2,2,2,4095,42),(8,1,2,2,4095,0),(16,4,2,0,0,0)]
        extent,code=check(tool,lower,ds,es)
        assert extent==4096
        bad=es.copy()
        bad[2]=(0,3,2,0,0,0)
        assert run(tool,encode(4096,ds,bad))==(3,b"")
        # No dependence on ordering of domain descriptors vs lifetime order.
        reverse=[(dep,op,3-d,3-t if t else 0,x,v) for dep,op,d,t,x,v in es]
        assert check(tool,lower,ds,reverse)[0]==4096
        for bad_ds,status in (
            ([(4096,8,3),ds[1]],2), ([(4096,8,0),ds[1]],2),
            ([(4096,8,8192),ds[1]],3), ([(0,8,1),ds[1]],2),
            ([(1,65,1),ds[1]],2), ([(2**64-1,64,1),ds[1]],3),
        ):
            assert run(tool,encode(4096,bad_ds,es))==(status,b"")
        for bad_es in (es[:-1],es+[(32,3,2,0,0,0)],[(1,3,1,0,0,0)]+es[1:]):
            assert run(tool,encode(4096,ds,bad_es))==(2,b"")
        good=encode(4096,ds,es)
        for i in range(len(good)):
            assert run(tool,good[:i])==(2,b"")
        assert run(tool,good+b"x")==(2,b"")
        static=materialize(folder/"static",execute(seed,(ROOT/"crystal/static/x86_64-linux.hex").read_bytes()))
        app=materialize(folder/"app",execute(static,manifest(b"x",code,b"\0",b"",extent)))
        assert run(app)==(42,b"")
    print("V6: 1280 layouts, 1280 negative checks, 2560 native executions, BSS reuse and bootstrap passed")


if __name__=="__main__":
    main()
