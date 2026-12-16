"""A2 fixed-block size optimum, framing and native audit."""
import hashlib
import random
import struct
import subprocess as sp
import tempfile
from pathlib import Path
from test_g1c import ROOT, materialize
from test_nice_adaptive import encode, run

def raw(rs):
    return bytes(x for q in rs for x in q)

def frame(m,n,payload):
    return bytes([m])+struct.pack("<Q",n)+payload

def best(rs,mask):
    c=[(len(v),m,v) for m in range(5) if mask>>m&1 and
       (m or not any(t for v,t in rs)) for v in [encode(rs,m)]]
    return min(c) if c else None

def model(rs,mask):
    g=best(rs,mask)
    if g is None:
        return None
    glob=frame(g[1],len(rs),g[2])
    blocks=[]
    for i in range(0,len(rs),256):
        b=best(rs[i:i+256],mask)
        assert b is not None
        blocks.append(bytes([b[1]])+b[2])
    seg=frame(5,len(rs),b"".join(blocks))
    return seg if len(seg)<len(glob) else glob

def assert_canonical(f,out):
    # Reconstruct the accepted representation from the decoded records.
    # This oracle never decodes bits using the native decoder's algorithm.
    m,n=struct.unpack_from("<BQ",f)
    assert len(out)==2*n
    rs=list(zip(out[::2],out[1::2]))
    assert all(t<=20 for v,t in rs)
    if m<5:
        assert m!=0 or all(t==0 for v,t in rs)
        assert f==frame(m,n,encode(rs,m))
    else:
        assert m==5 and n
        pos=9
        for i in range(0,n,256):
            mode=f[pos]
            block=rs[i:i+256]
            assert mode<5 and (mode!=0 or all(t==0 for v,t in block))
            payload=encode(block,mode)
            assert f[pos+1:pos+1+len(payload)]==payload
            pos+=1+len(payload)
        assert pos==len(f)

def req(rs,mask=31,budget=2**64-1):
    return struct.pack("<3Q",len(rs),budget,mask)+raw(rs)

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        seed=materialize(folder/"seed",bytes.fromhex((ROOT/"genesis/seed/x86_64-linux.hex").read_text()))
        nas=materialize(folder/"nas",bytes.fromhex((ROOT/"unified/x86_64-linux.hex").read_text()))
        tools=[]
        for i,(path,size,digest) in enumerate((
            ("adaptive/blocks/x86_64-linux",1199,"efd0941735f416c2a461fd3d6332e8b20b6ded9695da327b9b369311cfa20d5e"),
            ("adaptive/blocks/decode/x86_64-linux",878,"3e9d36e5555adbcac9aeed85314f70f7fa343e77989cd4ae8d42914f4926a7b2"))):
            src=ROOT/path
            image=bytes.fromhex(src.with_suffix(".hex").read_text())
            assert len(image)==size and hashlib.sha256(image).hexdigest()==digest
            sp.run(["as","--64","-o",str(folder/"audit.o"),str(src.with_suffix(".S"))],check=True)
            assert not sp.check_output(["nm","-u",str(folder/"audit.o")],text=True).strip()
            sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
            assert (folder/"audit").read_bytes()==image
            assert run(seed,src.with_suffix(".hex").read_bytes())==(0,image)
            assert run(nas,src.with_suffix(".nas0").read_bytes(),"0")==(0,image)
            tools.append(materialize(folder/f"tool{i}",image))
        enc,dec=tools
        rng=random.Random(826)
        count=0
        for n in (0,1,2,4,5,7,8,9,63,255,256,257,511,512,513,1024,21845):
            for profile in range(5):
                rs=[(rng.randrange(256),rng.randrange(1,21) if
                     (rng.random()<[0,.15,.3,1,0][profile] or profile==4 and i//256%2)
                     else 0) for i in range(n)]
                for mask in (1,2,4,8,16,31,17,5,12):
                    want=model(rs,mask)
                    for budget in (2**64-1,0 if want is None else len(want)-1,0 if want is None else len(want)):
                        exp=(3,b"") if want is None or len(want)>budget else (0,want)
                        assert run(enc,req(rs,mask,budget))==exp,(n,profile,mask,budget)
                        count+=1
                    if want is not None:
                        assert run(dec,want)==(0,raw(rs))
        for _ in range(500):
            n=rng.randrange(1025)
            rs=[(rng.randrange(256),rng.randrange(21) if i//256%2 else 0) for i in range(n)]
            mask=rng.randrange(1,32)
            want=model(rs,mask)
            assert run(enc,req(rs,mask))==((0,want) if want is not None else (3,b""))
            count+=1
            if want:
                assert run(dec,want)==(0,raw(rs))
        assert count==2795
        rs=[(i%256,0 if i<256 else 1) for i in range(512)]
        f=model(rs,31)
        assert f[0]==5
        for i in range(len(f)):
            assert run(dec,f[:i])==(2,b"")
        assert run(dec,f+b"\0")==(2,b"")
        assert run(dec,frame(5,0,b""))==(2,b"")
        for _ in range(500):
            b=bytearray(f)
            b[rng.randrange(len(b))]=rng.randrange(256)
            st,out=run(dec,b)
            if st==0:
                assert_canonical(b,out)
            else:
                assert st in (2,3) and not out
        # Deliberately nonoptimal but canonical frames, all 25 neighboring
        # mode pairs. The decoder must not confuse next block with padding.
        for first in range(5):
            for second in range(5):
                a=[(rng.randrange(256),rng.randrange(21) if first else 0) for _ in range(256)]
                b=[(rng.randrange(256),rng.randrange(21) if second else 0) for _ in range(17)]
                f2=frame(5,273,bytes([first])+encode(a,first)+bytes([second])+encode(b,second))
                assert run(dec,f2)==(0,raw(a+b))
                assert_canonical(f2,raw(a+b))
                assert run(dec,f2+b"\0")== (2,b"")
        for _ in range(1000):
            f2=frame(5,rng.randrange(1,270),rng.randbytes(rng.randrange(600)))
            status,out=run(dec,f2)
            if status==0:
                assert_canonical(f2,out)
            else:
                assert status==2 and not out
        for i in range(len(req([(42,0),(255,20)]))):
            assert run(enc,req([(42,0),(255,20)])[:i])==(2,b"")
        assert run(enc,req([(1,21)]))==(2,b"")
        assert run(enc,req([],0))==(2,b"")
        assert run(enc,req([],32))==(2,b"")
        assert run(enc,struct.pack("<3Q",21846,2**64-1,31))==(3,b"")
        assert run(enc,req([])+b"x")==(2,b"")
        assert run(dec,b"\0"*46431)==(3,b"")
        for tool,data in ((enc,req(rs)),(dec,f)):
            with open("/dev/full","wb") as full:
                assert sp.run([str(tool)],input=data,stdout=full,timeout=10).returncode==1
        print("A2: 2795 exact selections, 683 truncations, 500 mutated frames, 25 mode pairs, 1000 arbitrary frames, canonical reproduction passed")

if __name__=="__main__":
    main()
