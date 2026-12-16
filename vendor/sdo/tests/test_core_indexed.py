"""T1 checked packed reads: independent ISA oracle, full-value tests, and CI execution."""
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
from test_g1d import ROOT, G, TARGETS, execute, materialize, hex_image, run
from test_g1d_static import manifest, layout
from test_crystal_typed import packed_request

T1 = ROOT / "core/indexed_read/x86_64-linux"
MASK = (1 << 64) - 1


def request(target, n, w, extent=None, domain=1, index_domain=1):
    if extent is None:
        extent = (n*w+7)//8
    return target + struct.pack("<5Q", domain,index_domain,n,w,extent)


def oracle(target, n, w, i):
    # Independent assembly; labels are unique within each combined object.
    if target == b"a":
        return f"""
ldr x2,count{i}
cmp x1,x2
b.hs bad{i}
mov x3,#{w}
mul x4,x1,x3
add x4,x4,x3
mov x5,#0
loop{i}:
sub x4,x4,#1
lsr x6,x4,#3
ldrb w6,[x0,x6]
and x7,x4,#7
lsrv x6,x6,x7
and x6,x6,#1
orr x5,x6,x5,lsl #1
subs x3,x3,#1
b.ne loop{i}
mov x0,x5
ret
bad{i}: brk #0
.p2align 3
count{i}: .quad {n}
"""
    base,index = ("rdi","rsi") if target == b"x" else ("rcx","rdx")
    return f"""
mov r8,{base}
mov r9,{index}
movabs r10,{n}
cmp r9,r10
jae bad{i}
mov r10d,{w}
mov rdx,r9
imul rdx,r10
add rdx,r10
xor r9d,r9d
loop{i}:
dec rdx
mov rax,rdx
shr rax,3
movzx eax,byte ptr [r8+rax]
mov ecx,edx
and ecx,7
shr eax,cl
and eax,1
shl r9,1
or r9,rax
dec r10
jnz loop{i}
mov rax,r9
ret
bad{i}: ud2
"""


def check_isa(tool, folder):
    for target in (b"x",b"w",b"a"):
        # Include counts which require all 64 immediate bits.
        cases = [(w,257) for w in range(1,65)] + [(1,MASK),(2,1<<62)]
        code = b"".join(execute(tool,request(target,n,w)) for w,n in cases)
        src,obj = folder/"oracle.S",folder/"oracle.o"
        src.write_text((".intel_syntax noprefix\n" if target != b"a" else "") +
                       ".text\n" + "".join(oracle(target,n,w,i)
                                           for i,(w,n) in enumerate(cases)))
        cmd = ["clang","--target=aarch64-linux-gnu","-c"] if target==b"a" else ["as","--64"]
        sp.run(cmd+["-o",str(obj),str(src)],check=True)
        assert code==elf_text(obj),target
        assert len(code)==len(cases)*(88 if target==b"a" else 82)
        assert execute(tool,request(target,257,6,domain=123,index_domain=123)) == execute(tool,request(target,257,6))
    print("T1: 198 independent ISA/ABI oracle cases, compile-time domain erasure passed")


def check_read(tool, pack):
    rng = random.Random(42)
    reads = 0
    for w in range(1,65):
        for n in (1,3,7,17,257):
            values = [rng.getrandbits(w) for _ in range(n)]
            data = execute(pack,packed_request(b"b",w,values,(n*w+7)//8))
            assert data==sum(v<<(i*w) for i,v in enumerate(values)).to_bytes(len(data),"little")
            code=execute(tool,request(b"x",n,w,len(data)))
            with mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC) as mem:
                mem.write(code)
                f=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64)(ctypes.addressof(ctypes.c_char.from_buffer(mem)))
                arr=ctypes.create_string_buffer(data)
                for i,v in enumerate(values):
                    assert f(arr,i)==v,(w,n,i)
                    reads+=1
    assert reads==18240
    print("T1:",reads,"full-value dynamic reads across packed boundaries passed")
    good=request(b"x",3,6)
    for end in range(len(good)):
        assert run(tool,good[:end])==(2,b""),end
    for bad,status in (
        (good+b"x",2),(request(b"?",3,6),2),
        (request(b"x",3,6,domain=2),2),
        (request(b"x",3,6,domain=0,index_domain=0),2),
        (request(b"x",0,6),2),(request(b"x",3,0),2),
        (request(b"x",3,65),2),(request(b"x",3,6,extent=2),2),
        (request(b"x",3,6,extent=4),2),
        (request(b"x",MASK,2,extent=0),3),
    ):
        assert run(tool,bad)==(status,b""),(bad,status)


def build(output):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        seed=materialize(folder/"seed",hex_image(G/"seed/x86_64-linux.hex"))
        nas0=materialize(folder/"nas0",execute(seed,(G/"assembler/x86_64-linux.hex").read_bytes()))
        expected=execute(seed,T1.with_suffix(".hex").read_bytes())
        assert len(expected)==670
        assert hashlib.sha256(expected).hexdigest()=="a1a8d67ecee447dbaa33cdc4d0c12ad7f05cd4e66d06c6a17c55246d11483a0c"
        assert execute(nas0,T1.with_suffix(".nas0").read_bytes())==expected
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(T1.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==expected
        tool=materialize(folder/"indexed",expected)
        pack=materialize(folder/"packed",execute(seed,(ROOT/"core/packed/x86_64-linux.hex").read_bytes()))
        static=materialize(folder/"static",execute(seed,(ROOT/"crystal/static/x86_64-linux.hex").read_bytes()))
        check_isa(tool,folder)
        check_read(tool,pack)
        for target,(mode,arch,name) in TARGETS.items():
            for width in (6,33,64):
                data=execute(pack,packed_request(b"b",width,[(1<<width)-1,42,19],(3*width+7)//8))
                code=execute(tool,request(mode,3,width,len(data)))
                # Trusted ABI bridge for this test: replace second argument
                # (RW base from static entry) with index=1, fall through.
                # A64 .text payload starts at 252 mod 8 = 4, so four-byte
                # prefix also aligns the accessor literal.
                prefix=bytes.fromhex({"x":"be01000000","w":"ba01000000","a":"210080d2"}[mode.decode()])
                payload=prefix+code
                image=execute(static,manifest(mode,payload,data,b"",1))
                offsets,_=layout(mode,image,len(payload),len(data),0,1)
                assert image[offsets[1]:offsets[1]+len(data)]==data
                path=materialize(output/name.replace("return42",f"indexed{width}"),image)
                if mode==b"x":
                    assert run(path)==(42,b"")
            if mode==b"x":
                # Index equals N; trap before reading past packed storage.
                code=execute(tool,request(mode,3,6))
                for idx in (3,0xffffffff):
                    payload=b"\xbe"+struct.pack("<I",idx)+code
                    path=materialize(folder/"bad-index",execute(static,manifest(mode,payload,b"\0"*3,b"",1)))
                    assert run(path)==(-4,b"")
    print("T1: native bootstrap, audit, bounds traps and cross-target generation passed")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--execute",choices=TARGETS)
    args=parser.parse_args()
    if args.execute:
        for width in (6,33,64):
            path=args.output/TARGETS[args.execute][2].replace("return42",f"indexed{width}")
            path.chmod(0o755)
            assert run(path)==(42,b"")
        print(args.execute,"all three checked packed-access programs returned 42")
    else:
        build(args.output)


if __name__=="__main__":
    main()
