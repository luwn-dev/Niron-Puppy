"""A1 strict canonical decoding, independent encoder and A0 round-trip."""
import hashlib
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile
from test_g1c import ROOT, materialize
from test_nice_adaptive import encode, request, run

SRC=ROOT/"adaptive/decode/x86_64-linux"

def frame(m,n,payload):
    return bytes([m])+struct.pack("<Q",n)+payload

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        image=bytes.fromhex(SRC.with_suffix(".hex").read_text())
        assert len(image)==808
        assert hashlib.sha256(image).hexdigest()=="3b5abff20d3998bca8295acaed0b1f2e823f27f5260b91b72dbdb63d860d3d92"
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(SRC.with_suffix(".S"))],check=True)
        assert not sp.check_output(["nm","-u",str(folder/"audit.o")],text=True).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==image
        seed=materialize(folder/"seed",bytes.fromhex((ROOT/"genesis/seed/x86_64-linux.hex").read_text()))
        assert run(seed,SRC.with_suffix(".hex").read_bytes())==(0,image)
        nas=materialize(folder/"nas",bytes.fromhex((ROOT/"unified/x86_64-linux.hex").read_text()))
        assert run(nas,SRC.with_suffix(".nas0").read_bytes(),"0")==(0,image)
        dec=materialize(folder/"decode",image)
        enc=materialize(folder/"encode",bytes.fromhex((ROOT/"adaptive/x86_64-linux.hex").read_text()))
        rng=random.Random(44)
        cases=0
        for n in list(range(65))+[127,128,255,256,1024,21845]:
            for prob in (0,.15,.3,1):
                rs=[(rng.randrange(256),rng.randrange(1,21) if rng.random()<prob else 0) for _ in range(n)]
                raw=bytes(x for q in rs for x in q)
                for m in range(5):
                    if m==0 and any(t for v,t in rs):
                        continue
                    f=frame(m,n,encode(rs,m))
                    assert run(dec,f)==(0,raw),(m,n)
                    assert run(enc,request(rs,mask=1<<m))==(0,f)
                    cases+=1
                    if n<9:
                        for i in range(len(f)):
                            assert run(dec,f[:i])==(2,b""),(m,n,i)
                        assert run(dec,f+b"\0")==(2,b"")
        assert cases==1214
        # Soundness check for every accepted random frame: re-encoding
        # must reproduce the input exactly, including padding.
        for _ in range(3000):
            m=rng.randrange(5)
            n=rng.randrange(13)
            payload=rng.randbytes(rng.randrange(30))
            status,out=run(dec,frame(m,n,payload))
            if status==0:
                assert len(out)==2*n
                rs=list(zip(out[::2],out[1::2]))
                assert all(t<=20 for v,t in rs)
                assert m!=0 or all(t==0 for v,t in rs)
                assert encode(rs,m)==payload
            else:
                assert (status,out)==(2,b"")
        for m,n,payload in (
            (5,0,b""),(0,21846,b""),(1,1,b"\0\x15"),
            (2,1,b"\x01\0"),(2,1,b"\0\x80"),
            (3,1,b"\x02\0"),(3,1,b"\x01\0\0"),
            (3,1,b"\x01\0\x15"),(4,1,b"\0\x01"+b"\0"*6),
            (4,1,b"\0"*5+b"\x15\0\0"),
        ):
            assert run(dec,frame(m,n,payload))==((3 if n>21845 else 2),b"")
        assert run(dec,b"\0"*46431)==(3,b"")
        with open("/dev/full","wb") as full:
            assert sp.run([str(dec)],input=frame(0,1,b"!"),stdout=full,timeout=10).returncode==1
        print("NiCE-Adaptive A1: 1214 native round-trips, 3000 random frames, malformed/limit and reproduction passed",flush=True)

if __name__=="__main__":
    main()
