"""T2 packed updates: independent encoding and whole-storage oracle."""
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
from test_g1d_static import manifest
from test_core_indexed import request, MASK

T2 = ROOT / "core/indexed_write/x86_64-linux"


def oracle(target, n, w, i):
    if target == b"a":
        return f"""
ldr x3,count{i}
cmp x1,x3
b.hs bad{i}
mov x4,#{w}
cmp x4,#64
b.eq valid{i}
lsrv x5,x2,x4
cbnz x5,bad{i}
valid{i}:
mul x5,x1,x4
loop{i}:
lsr x6,x5,#3
and x7,x5,#7
mov x8,#1
lslv x8,x8,x7
ldrb w9,[x0,x6]
bic x9,x9,x8
and x10,x2,#1
lslv x10,x10,x7
orr x9,x9,x10
strb w9,[x0,x6]
lsr x2,x2,#1
add x5,x5,#1
subs x4,x4,#1
b.ne loop{i}
mov x0,#0
ret
bad{i}: brk #0
.p2align 3
count{i}: .quad {n}
"""
    base,index,value = ("rdi","rsi","rdx") if target == b"x" else ("rcx","rdx","r8")
    return f"""
mov r11,{value}
mov r8,{base}
mov r9,{index}
movabs rax,{n}
cmp r9,rax
jae bad{i}
mov r10d,{w}
cmp r10d,64
je valid{i}
mov ecx,r10d
mov rax,r11
shr rax,cl
test rax,rax
jnz bad{i}
valid{i}:
mov rdx,r9
imul rdx,r10
loop{i}:
mov rax,rdx
shr rax,3
mov ecx,edx
and ecx,7
movzx r9d,byte ptr [r8+rax]
btr r9d,ecx
test r11b,1
jz zero{i}
bts r9d,ecx
zero{i}:
mov byte ptr [r8+rax],r9b
shr r11,1
inc rdx
dec r10
jnz loop{i}
xor eax,eax
ret
bad{i}: ud2
"""


def assemble(folder, target, source):
    src,obj=folder/"oracle.S",folder/"oracle.o"
    src.write_text((".intel_syntax noprefix\n" if target!=b"a" else "")+".text\n"+source)
    cmd=["clang","--target=aarch64-linux-gnu","-c"] if target==b"a" else ["as","--64"]
    sp.run(cmd+["-o",str(obj),str(src)],check=True)
    return elf_text(obj)


def check_isa(tool,folder):
    for target in (b"x",b"w",b"a"):
        cases=[(w,257) for w in range(1,65)]+[(1,MASK),(2,1<<62)]
        code=b"".join(execute(tool,request(target,n,w)) for w,n in cases)
        assert code==assemble(folder,target,"".join(oracle(target,n,w,i) for i,(w,n) in enumerate(cases))),target
        assert len(code)==len(cases)*(112 if target==b"a" else 108)
        assert execute(tool,request(target,257,6,domain=123,index_domain=123))==execute(tool,request(target,257,6))
    print("T2: 198 ISA/ABI oracle cases, domain erasure passed")


def check_writes(tool):
    rng=random.Random(42)
    count=0
    for w in range(1,65):
        for n in (1,3,7,17,257):
            size=(n*w+7)//8
            values=[rng.getrandbits(w) for _ in range(n)]
            data=rng.randbytes(size)
            mask=(1<<w)-1
            orig=int.from_bytes(data,"little")
            code=execute(tool,request(b"x",n,w,size))
            with mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC) as mem:
                mem.write(code)
                f=ctypes.CFUNCTYPE(ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64)(ctypes.addressof(ctypes.c_char.from_buffer(mem)))
                for i,v in enumerate(values):
                    arr=ctypes.create_string_buffer(data)
                    assert f(arr,i,v)==0
                    expected=((orig&~(mask<<(i*w)))|(v<<(i*w))).to_bytes(size,"little")
                    assert arr.raw[:size]==expected and arr.raw[size:]==b"\0"
                    count+=1
    assert count==18240
    good=request(b"x",3,6)
    for end in range(len(good)):
        assert run(tool,good[:end])==(2,b"")
    for bad,status in (
        (good+b"x",2),(request(b"?",3,6),2),(request(b"x",3,6,domain=2),2),
        (request(b"x",3,6,domain=0,index_domain=0),2),(request(b"x",0,6),2),
        (request(b"x",3,0),2),(request(b"x",3,65),2),
        (request(b"x",3,6,extent=2),2),(request(b"x",3,6,extent=4),2),
        (request(b"x",MASK,2,extent=0),3),
    ):
        assert run(tool,bad)==(status,b"")
    print("T2: 18240 whole-storage writes and descriptor rejection passed")


def wrapper(folder, mode, code, initial, expected, index, value):
    # Test-only bridge: call emitted writer on the RW static region and
    # compare the entire region with an independent expected byte sequence.
    # This is not a trusted Niron source lowering.
    (folder/"writer.bin").write_bytes(code)
    (folder/"expected.bin").write_bytes(expected)
    if mode==b"a":
        source=f"""
stp x19,x30,[sp,#-16]!
mov x19,x1
mov x0,x19
mov x1,#{index}
mov x2,#{value}
bl writer
cbnz x0,fail
adr x3,expected
mov x4,#{len(expected)}
loop:
ldrb w5,[x19],#1
ldrb w6,[x3],#1
cmp w5,w6
b.ne fail
subs x4,x4,#1
b.ne loop
mov x0,#42
b done
fail:
mov x0,#1
done:
ldp x19,x30,[sp],#16
ret
.p2align 3
nop
writer:
.incbin "{folder/'writer.bin'}"
expected:
.incbin "{folder/'expected.bin'}"
.balign 4,0
"""
    else:
        init=("mov rbx,rsi\nmov rdi,rbx\nmov esi,"+str(index)+"\nmov edx,"+str(value)) if mode==b"x" else ("mov rbx,rdx\nmov rcx,rbx\nmov edx,"+str(index)+"\nmov r8d,"+str(value))
        shadow="sub rsp,32\n" if mode==b"w" else ""
        unshadow="add rsp,32\n" if mode==b"w" else ""
        source=f"""
push rbx
{shadow}{init}
call writer
test eax,eax
jnz fail
lea r10,[rip+expected]
mov ecx,{len(expected)}
loop:
mov al,[rbx]
cmp al,[r10]
jne fail
inc rbx
inc r10
dec ecx
jnz loop
mov eax,42
jmp done
fail:
mov eax,1
done:
{unshadow}pop rbx
ret
writer:
.incbin "{folder/'writer.bin'}"
expected:
.incbin "{folder/'expected.bin'}"
"""
    return assemble(folder,mode,source)


def build(output):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        seed=materialize(folder/"seed",hex_image(G/"seed/x86_64-linux.hex"))
        nas0=materialize(folder/"nas0",execute(seed,(G/"assembler/x86_64-linux.hex").read_bytes()))
        expected=execute(seed,T2.with_suffix(".hex").read_bytes())
        assert len(expected)==725
        assert hashlib.sha256(expected).hexdigest()=="2a9edd2678a70653a7df229a539eb31c58040b4c00f0cf6a215cde2966b03d03"
        assert execute(nas0,T2.with_suffix(".nas0").read_bytes())==expected
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(T2.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==expected
        tool=materialize(folder/"write",expected)
        static=materialize(folder/"static",execute(seed,(ROOT/"crystal/static/x86_64-linux.hex").read_bytes()))
        check_isa(tool,folder)
        check_writes(tool)
        for target,(mode,arch,name) in TARGETS.items():
            for width in (6,33,64):
                size=(3*width+7)//8
                data=b"\xa5"*size
                mask=((1<<width)-1)<<width
                changed=((int.from_bytes(data,"little")&~mask)|(42<<width)).to_bytes(size,"little")
                code=execute(tool,request(mode,3,width,size))
                payload=wrapper(folder,mode,code,data,changed,1,42)
                image=execute(static,manifest(mode,payload,b"\0",data,0))
                path=materialize(output/name.replace("return42",f"write{width}"),image)
                if mode==b"x":
                    assert run(path)==(42,b"")
            if mode==b"x":
                code=execute(tool,request(mode,3,6))
                for i,v in ((3,42),(1,64),(0xffffffff,0)):
                    payload=wrapper(folder,mode,code,b"\xa5"*3,b"\xa5"*3,i,v)
                    path=materialize(folder/"bad",execute(static,manifest(mode,payload,b"\0",b"\xa5"*3,0)))
                    assert run(path)==(-4,b"")
    print("T2: bootstrap, audit, bounds traps and cross-target generation passed")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--execute",choices=TARGETS)
    args=parser.parse_args()
    if args.execute:
        for width in (6,33,64):
            path=args.output/TARGETS[args.execute][2].replace("return42",f"write{width}")
            path.chmod(0o755)
            assert run(path)==(42,b"")
        print(args.execute,"all three packed write programs returned 42")
    else:
        build(args.output)


if __name__=="__main__":
    main()
