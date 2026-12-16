"""Independent streaming relocation oracle and native image audit."""
import struct, subprocess as sp, tempfile, random, hashlib
from pathlib import Path
from test_g1c import ROOT, materialize, run as pipe_run

def req(code,syms,relocs,base=0,budget=None):
    return struct.pack("<5Q",len(code) if budget is None else budget,base,len(code),len(syms),len(relocs))+b"".join(struct.pack("<Q",s) for s in syms)+b"".join(struct.pack("<3Q",*r) for r in relocs)+code

def run(tool,data):
    with tempfile.TemporaryFile() as f:
        f.write(data)
        f.seek(0)
        p=sp.run([str(tool)],stdin=f,capture_output=True,timeout=15)
        return p.returncode,p.stdout

def oracle(code,syms,relocs,base):
    out=bytearray(code)
    end=0
    for pos,idx,t in relocs:
        assert pos>=end and idx<len(syms) and t<=18
        s=syms[idx]
        w=8 if t==0 else 1 if t==2 else 4
        assert pos+w<=len(code)
        if t==0:
            v=base+s
        elif t in (1,2):
            v=s-pos-w
            assert -(1<<(8*w-1))<=v<(1<<(8*w-1))
            v&=(1<<(8*w))-1
        else:
            assert (base|pos|s)&3==0
            v=(s-pos)//4
            if t<5:
                assert -(1<<25)<=v<1<<25
                v=(v&0x3ffffff)|(0x14000000 if t==3 else 0x94000000)
            else:
                assert -(1<<18)<=v<1<<18
                v=((v&0x7ffff)<<5)|0x54000000|(t-5)
        out[pos:pos+w]=v.to_bytes(w,"little")
        end=pos+w
    return bytes(out)

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        src=ROOT/"fusion/link/x86_64-linux"
        image=bytes.fromhex(src.with_suffix(".hex").read_text())
        assert len(image)==937 and hashlib.sha256(image).hexdigest()=="8522912b2ed388933a28142993f3df4fc4fa818f458f372dca03a8764201a0fa"
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(src.with_suffix(".S"))],check=True)
        assert not sp.check_output(["nm","-u",str(folder/"audit.o")],text=True).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==image
        seed=materialize(folder/"seed",bytes.fromhex((ROOT/"genesis/seed/x86_64-linux.hex").read_text()))
        assert pipe_run(seed,src.with_suffix(".hex").read_bytes())==(0,image)
        nas=materialize(folder/"nas",bytes.fromhex((ROOT/"unified/x86_64-linux.hex").read_text()))
        p=sp.run([str(nas),"0"],input=src.with_suffix(".nas0").read_bytes(),capture_output=True,timeout=15)
        assert (p.returncode,p.stdout)==(0,image)
        tool=materialize(folder/"link",image)
        rng=random.Random(826)
        count=0
        for n in (0,1,7,8,4095,4096,4097,65536,65537,1048576):
            code=rng.randbytes(n)
            assert run(tool,req(code,[],[]))==(0,code)
            count+=1
        code=rng.randbytes(1024*1024)
        syms=[i*4 for i in range(10000)]+[len(code)]
        rs=[(i*8,i,0 if i%2 else 1) for i in range(10000)]
        assert run(tool,req(code,syms,rs,0x400000))==(0,oracle(code,syms,rs,0x400000))
        count+=1
        for _ in range(500):
            n=rng.randrange(16,8192)//4*4
            code=rng.randbytes(n)
            syms=[rng.randrange(n//4+1)*4 for _ in range(32)]
            rs=[]
            for pos in range(0,n-8,16):
                if rng.random()<.1:
                    rs.append((pos,rng.randrange(32),rng.choice([0,1,*range(3,19)])))
            assert run(tool,req(code,syms,rs,0x400000))==(0,oracle(code,syms,rs,0x400000))
            count+=1
        for delta in (-129,-128,127,128):
            pos=256
            s=pos+1+delta
            code=b"\0"*512
            rs=[(pos,0,2)]
            want=(0,oracle(code,[s],rs,0)) if -128<=delta<=127 else (2,b"")
            assert run(tool,req(code,[s],rs))==want
            count+=1
        for t in range(3,19):
            for pos,s in [(0,4),(4,0),(0,0)]:
                code=b"\0"*8
                rs=[(pos,0,t)]
                assert run(tool,req(code,[s],rs))==(0,oracle(code,[s],rs,0))
                count+=1
        assert count==563
        d=req(b"\0"*16,[4],[(0,0,1)])
        for i in range(len(d)):
            assert run(tool,d[:i])==(2,b"")
        for data in (d+b"x",req(b"\0"*16,[17],[]),req(b"\0"*16,[],[(0,0,1)]),
                     req(b"\0"*16,[0],[(0,0,19)]),req(b"\0"*16,[0],[(0,0,0),(4,0,1)]),
                     req(b"\0"*16,[0],[(9,0,0)]),req(b"\0"*16,[1],[(0,0,3)]),
                     req(b"\0"*16,[0],[(1,0,3)]),req(b"\0"*16,[0],[(0,0,3)],1)):
            assert run(tool,data)==(2,b"")
        for data in (req(b"abc",[],[],budget=2),req(b"abc",[],[],base=2**64-2),
                     struct.pack("<5Q",0,0,0,2**64-1,0),struct.pack("<5Q",0,0,0,0,2**64-1)):
            assert run(tool,data)==(3,b"")
        assert pipe_run(tool,d)==(1,b"")
        with tempfile.TemporaryFile() as f,open("/dev/full","wb") as full:
            f.write(d)
            f.seek(0)
            assert sp.run([str(tool)],stdin=f,stdout=full,timeout=15).returncode==1
        # A real cross-region call: caller and callee are separated by 128 KiB.
        # call rel32; ret; padding; mov eax,42; ret.
        code=b"\xe8\0\0\0\0\xc3"+b"\x90"*(131072-6)+b"\xb8\x2a\0\0\0\xc3"
        status,out=run(tool,req(code,[131072],[(1,0,1)]))
        assert status==0 and out==oracle(code,[131072],[(1,0,1)],0)
        # Native ELF fixture, entry calls function, exits with its value.
        stub=b"\xe8\x0e\0\0\0\x89\xc7\xb8\x3c\0\0\0\x0f\x05"+b"\x90"*5
        # entry call points to start of the linked payload at offset 19.
        payload=stub+out
        header=struct.pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01"+b"\0"*9,
                           2,62,1,0x400078,64,0,0,64,56,1,0,0,0)
        ph=struct.pack("<II6Q",1,5,0,0x400000,0x400000,120+len(payload),120+len(payload),4096)
        executable=materialize(folder/"large",header+ph+payload)
        assert pipe_run(executable,b"")== (42,b"")
        print("NiCE-Fusion L0: 563 differential/boundary cases, 1 MiB / 10001 symbols / 10000 fixups; native 128 KiB cross-region call, canonical images and errors passed")

if __name__=="__main__":
    main()
