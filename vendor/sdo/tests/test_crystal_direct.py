"""Direct binary IR: native bootstrap, independent ISA oracle and execution."""
import argparse
import ctypes
import hashlib
import mmap
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

from test_g1c import elf_text
from test_g1d import ROOT, G, CR, TARGETS, execute, materialize, hex_image, run, verify_image

DIRECT = ROOT / "crystal/direct/x86_64-linux"
MASK = (1 << 64) - 1
OPS = {2: lambda a,b: a+b, 3: lambda a,b: a-b,
       4: lambda a,b: a^b, 5: lambda a,b: a&b, 6: lambda a,b: a|b}


def request(target, budget, seq):
    return (target + struct.pack("<Q", budget) +
            b"".join(b"\1" + struct.pack("<Q", x) if isinstance(x,int)
                     else bytes([x[0]]) for x in seq) + b"\0")


def asm(target, seq):
    out = []
    for x in seq:
        if isinstance(x,int):
            if target == b"x":
                out += [f"movabs rax,{x}", "push rax"]
            else:
                out += [f"movz x0, #{x&65535}"] + [
                    f"movk x0, #{(x>>i)&65535}, lsl #{i}" for i in (16,32,48)
                ] + ["str x0,[sp,#-16]!"]
        else:
            op = x[0]-2
            if target == b"x":
                mnemonic = ["add","sub","xor","and","or"][op]
                out += ["pop rcx","pop rax",f"{mnemonic} rax,rcx","push rax"]
            else:
                mnemonic = ["add","sub","eor","and","orr"][op]
                out += ["ldr x1,[sp],#16","ldr x0,[sp],#16",
                        f"{mnemonic} x0,x0,x1","str x0,[sp,#-16]!"]
    out += ["pop rax","ret"] if target == b"x" else ["ldr x0,[sp],#16","ret"]
    return "\n".join(out)+"\n"


def evaluate(seq):
    stack = []
    for x in seq:
        if isinstance(x,int):
            stack.append(x)
        else:
            b,a = stack.pop(),stack.pop()
            stack.append(OPS[x[0]](a,b)&MASK)
    assert len(stack)==1
    return stack[0]


def cases():
    rng = random.Random(42)
    result = [[19,23,(2,)], [0,1,(3,)], [MASK,1,(2,)],
              [0x123456789abcdef0,0xfedcba9876543210,(4,)]]
    for _ in range(120):
        n = rng.randrange(1,20)
        seq,depth = [],0
        for _ in range(n):
            seq.append(rng.getrandbits(64))
            depth += 1
            while depth>1 and rng.randrange(2):
                seq.append((rng.randrange(2,7),))
                depth -= 1
        while depth>1:
            seq.append((rng.randrange(2,7),))
            depth -= 1
        result.append(seq)
    return result


def execute_u64(code):
    # Test-only executable mapping. The emitted ELF/PE uses RX code.
    with mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC) as mem:
        mem.write(code)
        func = ctypes.CFUNCTYPE(ctypes.c_uint64)(ctypes.addressof(ctypes.c_char.from_buffer(mem)))
        return func()


def test_emitter(tool, folder):
    seqs = cases()
    for target,slot in ((b"x",8),(b"a",16)):
        chunks = [execute(tool,request(target,1024,seq)) for seq in seqs]
        source,obj = folder/"oracle.S",folder/"oracle.o"
        source.write_text((".intel_syntax noprefix\n" if target==b"x" else "")+
                          ".text\n"+"".join(asm(target,seq) for seq in seqs))
        if target==b"x":
            sp.run(["as","--64","-o",str(obj),str(source)],check=True)
            for code,seq in zip(chunks,seqs):
                assert execute_u64(code)==evaluate(seq)
        else:
            sp.run(["clang","--target=aarch64-linux-gnu","-c",str(source),"-o",str(obj)],check=True)
        assert b"".join(chunks)==elf_text(obj)
        for n in (1,100):
            seq=[1]*n+[(2,)]*(n-1)
            assert execute(tool,request(target,n*slot,seq))
            assert run(tool,request(target,n*slot-1,seq))==(3,b"")
        for data,status in (
            (b"",2),(request(target,0,[1]),3),(request(target,128,[]),2),
            (request(target,128,[(2,)]),2),(request(target,128,[1,2]),2),
            (request(target,128,[1])+b"\0",2),(request(target,128,[1])[:-1],2),
            (target+struct.pack("<Q",128)+b"\xff",2),
            (target+struct.pack("<Q",128)+b"\1\1",2),
            (request(target,1<<20,[0]*4000+[(2,)]*3999),3),
        ):
            assert run(tool,data)==(status,b""),(target,status,len(data))
        # Last complete expression fitting the flat writer's output budget.
        n=3853 if target==b"x" else 1819
        seq=[1]*n+[(2,)]*(n-1)
        actual=execute(tool,request(target,n*slot,seq))
        assert len(actual)==(17*n-4 if target==b"x" else 36*n-8)
        assert len(actual)<=65500
        assert run(tool,request(target,(n+1)*slot,[1]*(n+1)+[(2,)]*n))==(3,b"")
    assert run(tool,request(b"?",128,[1]))==(2,b"")
    print("Direct D0: 248 oracle programs, 124 full u64 executions, bounds and invalid IR passed")


def build(output):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)
        seed=materialize(folder/"seed",hex_image(G/"seed/x86_64-linux.hex"))
        nas0=materialize(folder/"nas0",execute(seed,(G/"assembler/x86_64-linux.hex").read_bytes()))
        expected=execute(seed,DIRECT.with_suffix(".hex").read_bytes())
        assert len(expected)==753
        assert hashlib.sha256(expected).hexdigest()=="520a23cc81740f44fea5d39cde729d2fae0e06b500fb2b96a3ce0cb159e965e4"
        actual=execute(nas0,DIRECT.with_suffix(".nas0").read_bytes())
        assert actual==expected
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(DIRECT.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==expected
        tool=materialize(folder/"direct",actual)
        test_emitter(tool,folder)
        # Ordinary compilation path: direct emitter -> binary flat packer.
        # NAS is not invoked after materializing the tools.
        packer=materialize(folder/"crystal-pack",execute(seed,(CR/"x86_64-linux.hex").read_bytes()))
        for target,(mode,arch,name) in TARGETS.items():
            ir=hex_image(ROOT/"examples"/f"direct42-{arch}.ir.hex")
            assert ir==request(b"a" if arch=="a64" else b"x",32 if arch=="a64" else 16,[19,23,(2,)])
            payload=execute(tool,ir)
            image=execute(packer,mode+payload)
            verify_image(target,image,payload)
            assert image==execute(packer,mode+execute(tool,ir))
            path=materialize(output/name.replace("return42","direct42"),image)
            if target=="x86_64-linux":
                assert run(path)==(42,b"")
        print("Direct D0: bootstrap, deterministic ELF/PE generation and Linux execution passed")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--execute",choices=TARGETS)
    args=parser.parse_args()
    if args.execute:
        path=args.output/TARGETS[args.execute][2].replace("return42","direct42")
        path.chmod(0o755)
        assert run(path)==(42,b"")
        print(args.execute,"directly generated program returned 42")
    else:
        build(args.output)


if __name__=="__main__":
    main()
