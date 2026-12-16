"""D1 register-cache lowering: native bootstrap, differential tests and ABI execution."""
import argparse
import hashlib
from pathlib import Path
import random
import subprocess as sp
import tempfile

from test_g1c import elf_text
from test_g1d import ROOT, G, CR, TARGETS, execute, materialize, hex_image, run, verify_image
from test_crystal_direct import request, evaluate, execute_u64, MASK

DIRECT = ROOT / "crystal/direct_reg/x86_64-linux"
D0 = ROOT / "crystal/direct/x86_64-linux"


def asm(target, seq):
    out = []
    regs = ["rax","rcx","rdx","r8","r9"] if target==b"x" else [f"x{i}" for i in range(5)]
    low = ["eax","ecx","edx","r8d","r9d"]

    def push(r):
        out.append(f"push {regs[r]}" if target==b"x" else f"str {regs[r]},[sp,#-16]!")

    def pop(r):
        out.append(f"pop {regs[r]}" if target==b"x" else f"ldr {regs[r]},[sp],#16")

    depth = 0
    for x in seq:
        if isinstance(x,int):
            r = min(depth,3)
            depth += 1
            if target==b"x":
                out.append(f"mov {low[r]},{x}" if x<=0xffffffff else f"movabs {regs[r]},{x}")
            else:
                out.append(f"movz {regs[r]},#{x&65535}")
                for i in (16,32,48):
                    if (x>>i)&65535:
                        out.append(f"movk {regs[r]},#{(x>>i)&65535},lsl #{i}")
            if depth>3:
                push(r)
        else:
            if depth<=3:
                l,r = depth-2,depth-1
            else:
                r=3
                pop(r)
                l=2 if depth==4 else 4
                if depth>4:
                    pop(l)
            op=(["add","sub","xor","and","or"] if target==b"x" else
                ["add","sub","eor","and","orr"])[x[0]-2]
            out.append(f"{op} {regs[l]},{regs[r]}" if target==b"x" else
                       f"{op} {regs[l]},{regs[l]},{regs[r]}")
            if depth>4:
                push(l)
            depth-=1
    assert depth==1
    return "\n".join(out+["ret"])+"\n"


def cases():
    rng=random.Random(42)
    result=[[19,23,(2,)],[0,1,(3,)],[MASK,1,(2,)],
            [1,2,3,4,5,(3,),(2,),(4,),(6,)],[0x100000000,0xffffffff,(5,)]]
    for _ in range(250):
        seq,depth=[],0
        for _ in range(rng.randint(1,35)):
            seq.append(rng.choice([rng.getrandbits(64),rng.getrandbits(32),rng.getrandbits(16),0]))
            depth+=1
            while depth>1 and rng.randrange(3)==0:
                seq.append((rng.randrange(2,7),))
                depth-=1
        while depth>1:
            seq.append((rng.randrange(2,7),))
            depth-=1
        result.append(seq)
    return result


def test_emitter(tool,d0,folder):
    seqs=cases()
    for target,slot in ((b"x",8),(b"a",16)):
        chunks=[execute(tool,request(target,1024,seq)) for seq in seqs]
        source,obj=folder/"oracle.S",folder/"oracle.o"
        source.write_text((".intel_syntax noprefix\n" if target==b"x" else "")+
                          ".text\n"+"".join(asm(target,seq) for seq in seqs))
        if target==b"x":
            sp.run(["as","--64","-o",str(obj),str(source)],check=True)
            for code,seq in zip(chunks,seqs):
                assert execute_u64(code)==evaluate(seq)
        else:
            sp.run(["clang","--target=aarch64-linux-gnu","-c",str(source),"-o",str(obj)],check=True)
        assert b"".join(chunks)==elf_text(obj)
        previous=execute(d0,request(target,1024,seqs[0]))
        assert len(previous)==(30 if target==b"x" else 64)
        assert len(chunks[0])==(14 if target==b"x" else 16)
        assert execute(tool,request(target,0,seqs[0]))==chunks[0]
        for n in (1,2,3,4,5,100):
            seq=[1]*n+[(2,)]*(n-1)
            budget=max(0,n-3)*slot
            assert execute(tool,request(target,budget,seq))
            if budget:
                assert run(tool,request(target,budget-1,seq))==(3,b"")
        for data in (b"", request(target,0,[]),request(target,0,[(2,)]),
                     request(target,0,[1,2]),request(target,0,[1])+b"\0",
                     request(target,0,[1])[:-1], target+b"\0"*8+b"\xff",
                     target+b"\0"*8+b"\1\1"):
            assert run(tool,data)==(2,b""),(target,data)
        assert run(tool,request(target,1<<20,[MASK]*8000+[(2,)]*7999))==(3,b"")
        # A long shallow expression crosses the output boundary without spilling.
        # x64 size 5 + n*(5+3) + 1; ARM64 4 + n*(4+4) + 4.
        n=8186 if target==b"x" else 8186
        seq=[1]+[x for _ in range(n) for x in (1,(2,))]
        code=execute(tool,request(target,0,seq))
        assert len(code)==(6+8*n if target==b"x" else 8+8*n)
        assert run(tool,request(target,0,seq+[1,(2,)]))==(3,b"")
        print(target.decode(),len(seqs),"programs; D0/D1 example bytes",len(previous),len(chunks[0]))
    assert run(tool,request(b"?",128,[1]))==(2,b"")


def build(output):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)
        seed=materialize(folder/"seed",hex_image(G/"seed/x86_64-linux.hex"))
        nas0=materialize(folder/"nas0",execute(seed,(G/"assembler/x86_64-linux.hex").read_bytes()))
        expected=execute(seed,DIRECT.with_suffix(".hex").read_bytes())
        assert len(expected)==1040
        assert hashlib.sha256(expected).hexdigest()=="2fb1c009b30d6b23fe93cf0982e0f47b861be07001c1755452530809f2ebb1e6"
        actual=execute(nas0,DIRECT.with_suffix(".nas0").read_bytes())
        assert actual==expected
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(DIRECT.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==expected
        tool=materialize(folder/"direct-reg",actual)
        d0=materialize(folder/"direct",execute(seed,D0.with_suffix(".hex").read_bytes()))
        test_emitter(tool,d0,folder)
        packer=materialize(folder/"crystal-pack",execute(seed,(CR/"x86_64-linux.hex").read_bytes()))
        for target,(mode,arch,name) in TARGETS.items():
            isa=b"a" if arch=="a64" else b"x"
            slot=16 if isa==b"a" else 8
            for stem,seq,budget in (
                ("reg42",[19,23,(2,)],0),
                ("spill42",[1,2,3,4,32,(2,),(2,),(2,),(2,)],2*slot),
            ):
                assert evaluate(seq)==42
                payload=execute(tool,request(isa,budget,seq))
                image=execute(packer,mode+payload)
                verify_image(target,image,payload)
                assert image==execute(packer,mode+payload)
                path=materialize(output/name.replace("return42",stem),image)
                if target=="x86_64-linux":
                    assert run(path)==(42,b"")
    print("D1: native bootstrap, ISA oracle, u64 execution, budget and cross-target generation passed")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--execute",choices=TARGETS)
    args=parser.parse_args()
    if args.execute:
        for stem in ("reg42","spill42"):
            path=args.output/TARGETS[args.execute][2].replace("return42",stem)
            path.chmod(0o755)
            assert run(path)==(42,b"")
        print(args.execute,"register and spill programs returned 42")
    else:
        build(args.output)


if __name__=="__main__":
    main()
