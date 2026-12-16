"""Independent exact-selection, framing, and canonical-image audit."""
import hashlib
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

from test_nice_codecs import reference
from test_g1c import ROOT, materialize

SRC=ROOT/"adaptive/x86_64-linux"

def encode(rs,m):
    if m==0:
        return bytes(v for v,t in rs)
    if m==1:
        return bytes(x for q in rs for x in q)
    return reference(rs,("prefix","mask","block")[m-2])

def request(rs,budget=2**64-1,policy=0,mask=31,costs=(0,)*5):
    return struct.pack("<9Q",len(rs),budget,policy,mask,*costs)+bytes(x for q in rs for x in q)

def run(tool,data,mode=None):
    p=sp.run([str(tool)]+([mode] if mode is not None else []),input=data,capture_output=True,timeout=10)
    return p.returncode,p.stdout

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        image=bytes.fromhex(SRC.with_suffix(".hex").read_text())
        assert len(image)==1026
        assert hashlib.sha256(image).hexdigest()=="e407fcdd3fae65063b63830c18e19dd168b0faebc7aa4fe6c2f16a74191efceb"
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(SRC.with_suffix(".S"))],check=True)
        assert not sp.check_output(["nm","-u",str(folder/"audit.o")],text=True).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==image
        seed=materialize(folder/"seed",bytes.fromhex((ROOT/"genesis/seed/x86_64-linux.hex").read_text()))
        assert run(seed,SRC.with_suffix(".hex").read_bytes())==(0,image)
        nas=materialize(folder/"nas",bytes.fromhex((ROOT/"unified/x86_64-linux.hex").read_text()))
        assert run(nas,SRC.with_suffix(".nas0").read_bytes(),"0")==(0,image)
        tool=materialize(folder/"adaptive",image)
        rng=random.Random(826)
        cases=0
        def check(rs,budget,policy,mask,costs):
            nonlocal cases
            candidates=[]
            for m in range(5):
                if not (mask>>m&1) or (m==0 and any(t for v,t in rs)):
                    continue
                frame=bytes([m])+struct.pack("<Q",len(rs))+encode(rs,m)
                if len(frame)<=budget:
                    candidates.append((len(frame),costs[m],m,frame))
            want=(0,min(candidates,key=lambda x:(x[policy],x[1-policy],x[2]))[3]) if candidates else (3,b"")
            assert run(tool,request(rs,budget,policy,mask,costs))==want,(len(rs),budget,policy,mask,costs)
            cases+=1
        for n in list(range(65))+[127,128,255,256,1024,21845]:
            for prob in (0,.15,.3,1):
                rs=[(rng.randrange(256),rng.randrange(1,21) if rng.random()<prob else 0) for _ in range(n)]
                for mask in (1,2,4,8,16,31):
                    for policy in (0,1):
                        check(rs,2**64-1,policy,mask,tuple(rng.getrandbits(64) for _ in range(5)))
                for budget in (0,8,9,n+9,2*n+9,random.Random(n).randrange(2*n+10)):
                    check(rs,budget,0,31,(0,)*5)
        for _ in range(1000):
            rs=[(rng.randrange(256),rng.randrange(21)) for _ in range(rng.randrange(100))]
            check(rs,rng.randrange(220),rng.randrange(2),rng.randrange(1,32),tuple(rng.randrange(10) for _ in range(5)))
        assert cases==6112
        raw=request([(42,0),(255,20)])
        for i in range(len(raw)):
            assert run(tool,raw[:i])==(2,b"")
        assert run(tool,raw+b"x")==(2,b"")
        for off,value,status in ((0,21846,3),(16,2,2),(24,0,2),(24,32,2)):
            data=bytearray(raw)
            struct.pack_into("<Q",data,off,value)
            assert run(tool,data)==(status,b"")
        for tag in range(21,256):
            assert run(tool,request([(42,tag)]))==(2,b"")
        with open("/dev/full","wb") as full:
            assert sp.run([str(tool)],input=raw,stdout=full,timeout=10).returncode==1
        print("NiCE-Adaptive A0: 6112 exact selection/encoding cases, invalid input, native reproduction passed",flush=True)

if __name__=="__main__":
    main()
