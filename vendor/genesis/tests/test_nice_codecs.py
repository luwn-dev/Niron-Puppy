"""Independent test-only harness for experimental trusted native codecs."""
import ctypes as C
import hashlib
from pathlib import Path
import random
import statistics
import subprocess as sp
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"research/nice-codecs/x86_64-linux"
MODES=("prefix","mask","block")
SYMBOLS={"prefix_encode":(0,119),"prefix_decode":(119,102),
         "mask_encode":(221,97),"mask_decode":(318,87),
         "block_encode":(405,95),"block_decode":(500,85),
         "plain_copy":(585,17)}

def reference(rs,mode):
    out=bytearray()
    if mode=="block":
        for i in range(0,len(rs),5):
            block=rs[i:i+5]
            rank=0
            for v,t in block:
                rank=rank*21+t
            out.extend(bytes(v for v,t in block).ljust(5,b"\0"))
            out.extend(rank.to_bytes(3,"little"))
    elif mode=="prefix":
        bits=acc=0
        for v,t in rs:
            x,w=(v<<1,9) if t==0 else ((v<<6)|(t<<1)|1,14)
            acc|=x<<bits
            bits+=w
            while bits>=8:
                out.append(acc&255)
                acc>>=8
                bits-=8
        if bits:
            out.append(acc)
    else:
        for i in range(0,len(rs),8):
            block=rs[i:i+8]
            out.append(sum((t!=0)<<j for j,(v,t) in enumerate(block)))
            out.extend(v for v,t in block)
            out.extend(t for v,t in block if t)
    return bytes(out)

def check(d,rs):
    n=len(rs)
    raw=bytes(x for v,t in rs for x in (v,t))
    src=C.create_string_buffer(raw)
    buf=C.create_string_buffer(3*n+8)
    out=C.create_string_buffer(2*n+8)
    for mode in MODES:
        enc=getattr(d,mode+"_encode")
        dec=getattr(d,mode+"_decode")
        C.memset(buf,0xa5,len(buf))
        k=enc(src,buf,n)
        want=reference(rs,mode)
        assert k==len(want) and buf.raw[:k]==want,(mode,n,k,len(want))
        assert buf.raw[k:]==b"\xa5"*(len(buf)-k)
        C.memset(C.addressof(buf)+k,0,3)
        C.memset(out,0xa5,len(out))
        assert dec(buf,out,n)==k and out.raw[:2*n]==raw,(mode,n)
        assert out.raw[2*n:]==b"\xa5"*(len(out)-2*n)
    return src,buf,out

def main():
    assert (5376**5-1).bit_length()==62
    assert (5376**8-1).bit_length()==100
    assert (21**5-1).bit_length()==22
    # Conditional balanced prefix subtree, twelve 4-bit and eight 5-bit codes.
    words=[format(t,"04b") for t in range(12)]+[format(t,"05b") for t in range(24,32)]
    assert len(words)==20 and len(set(words))==20
    assert all(not b.startswith(a) for a in words for b in words if a!=b)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        obj=folder/"codecs.o"
        audit=folder/"codecs.bin"
        lib=folder/"codecs.so"
        sp.run(["as","--64","-o",str(obj),str(SRC.with_suffix(".S"))],check=True)
        assert not sp.check_output(["nm","-u",str(obj)],text=True).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(obj),str(audit)],check=True)
        raw=audit.read_bytes()
        assert len(raw)==602
        assert hashlib.sha256(raw).hexdigest()=="701bee4376a81f1dc8ce7eca88c03060d2f8cdcb9e96251e78e05e38dc769f22"
        assert bytes.fromhex(SRC.with_suffix(".hex").read_text())==raw
        nm=sp.check_output(["nm","-g","--defined-only","-S",str(obj)],text=True)
        found={}
        for line in nm.splitlines():
            pos,size,kind,name=line.split()
            if kind=="T":
                found[name]=(int(pos,16),int(size,16))
        assert found==SYMBOLS
        sp.run(["ld","-shared","-o",str(lib),str(obj)],check=True)
        d=C.CDLL(str(lib))
        for symbol in SYMBOLS:
            f=getattr(d,symbol)
            f.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64]
            f.restype=C.c_uint64
        rng=random.Random(826)
        for i in range(8):
            for t in range(21):
                for v in range(256):
                    check(d,[(1,0)]*i+[(v,t)])
        for n in list(range(65))+[127,128,255,256,1024,21845]:
            for p in (0,.15,.3,1):
                check(d,[(rng.randrange(256),rng.randrange(1,21) if rng.random()<p else 0)
                         for _ in range(n)])
        print("PASS 43008 value/tag/position tests + 284 boundary cases; exact outputs and canaries",flush=True)
        n=21845
        for p in (0,.15,.3,1):
            rs=[(rng.randrange(256),rng.randrange(1,21) if rng.random()<p else 0)
                for _ in range(n)]
            src,buf,out=check(d,rs)
            print("p",p,"markers",sum(t!=0 for v,t in rs),"dense16",2*n,flush=True)
            samples=[]
            for _ in range(21):
                start=time.perf_counter_ns()
                for i in range(100):
                    d.plain_copy(src,out,n)
                samples.append((time.perf_counter_ns()-start)/100/1000)
            assert out.raw[:2*n]==src.raw[:2*n]
            print("plain_copy",round(statistics.median(samples),3),flush=True)
            for mode in MODES:
                enc=getattr(d,mode+"_encode")
                dec=getattr(d,mode+"_decode")
                k=enc(src,buf,n)
                C.memset(C.addressof(buf)+k,0,3)
                times=[]
                for f,a,b in ((enc,src,buf),(dec,buf,out)):
                    samples=[]
                    for _ in range(21):
                        start=time.perf_counter_ns()
                        for i in range(100):
                            f(a,b,n)
                        samples.append((time.perf_counter_ns()-start)/100/1000)
                    times.append(round(statistics.median(samples),3))
                print(mode,k,times,flush=True)

if __name__=="__main__":
    main()
