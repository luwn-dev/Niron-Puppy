# Apache-2.0. Linux AMD64 fixed bootstrap recipe. No interpreter or libc.
# Audit with GNU as, bootstrap from the paired commented HEX through G0.
.intel_syntax noprefix
.text
base = 0x400000
image:
.byte 127,69,76,70,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad base+entry-image,64,0
.long 0
.short 64,56,1,0,0,0
.long 1,5
.quad 0,base,base,end-image,end-image,4096

# Use a private, fresh work directory. All outputs live under work/.
entry:
    cld
    # No arguments for Core. "tcc" emits TinyCC A. "ncc" builds NironCC and runs a probe.
    mov r8,[rsp]
    cmp r8,1
    je start
    cmp r8,2
    jne invalid
    mov rsi,[rsp+16]
    lea rdi,[rip+flag]
    mov ecx,4
    repe cmpsb
    je start
    mov rsi,[rsp+16]
    lea rdi,[rip+nccflag]
    mov ecx,4
    repe cmpsb
    jne invalid
    mov r8d,3
start:
    sub rsp, 131104
    mov eax,83
    lea rdi,[rip+work]
    mov esi,0700
    syscall
    test eax,eax
    js io
    lea r12,[rip+steps]
next:
    mov rax,[r12]
    test rax,rax
    jz done
    cmp rax,2
    jne regular
    cmp r8,3
    je use_ncc
    cmp r8,1
    je done
    jmp advance
regular:
    cmp rax,1
    je join
    mov eax,57
    syscall
    test eax,eax
    js io
    jz child
    mov edi,eax
wait:
    mov eax,61
    mov rsi,rsp
    xor edx,edx
    xor r10d,r10d
    syscall
    cmp eax,-4
    je wait
    test eax,eax
    js io
    mov eax,[rsp]
    cmp QWORD PTR [r12+24],-1
    jne normal_status
    cmp eax,42*256               # wait4 exit 42, no signal
    jne invalid
    jmp done
normal_status:
    test eax,eax
    jnz failed
    mov rdi,[r12+8]
    test rdi,rdi
    jz advance
    cmp QWORD PTR [r12+24],0
    je advance
    cmp QWORD PTR [r12+24],4096
    jne permit
    mov eax,4
    lea rsi,[rsp+16]
    syscall
    test eax,eax
    js io
    cmp QWORD PTR [rsp+16+48],4096
    ja limit
    mov eax,76
    mov esi,4096
    syscall
    test eax,eax
    js io
permit:
    mov eax,90
    mov esi,0700
    syscall
    test eax,eax
    js io
advance:
    add r12,32
    jmp next
use_ncc:
    lea r12,[rip+nccsteps]
    jmp next
child:
    mov rdi,[r12+16]
    test rdi,rdi
    jz output
    xor esi,esi
    call redirect
output:
    mov rdi,[r12+8]
    test rdi,rdi
    jz launch
    mov esi,1
    call redirect
launch:
    mov rsi,[r12]
    mov rdi,[rsi]
    xor edx,edx
    mov eax,59
    syscall
    jmp io
redirect:
    mov ebp,esi
    test esi,esi
    jz opening
    mov esi,193
    mov edx,0600
opening:
    mov eax,2
    syscall
    cmp eax,3
    jl io
    mov edi,eax
    mov esi,ebp
    mov eax,33
    syscall
    test eax,eax
    js io
closefd:
    mov eax,3
    syscall
    test eax,eax
    js io
    ret

# Join a fixed list of trusted translation units. Strip only two exact
# header directives at line starts. Reject unterminated or oversized units.
join:
    lea rdi,[rip+combined]
    mov esi,193
    mov edx,0600
    mov eax,2
    syscall
    test eax,eax
    js io
    mov r13d,eax
    lea r14,[rip+units]
unit:
    mov rdi,[r14]
    test rdi,rdi
    jz joined
    add r14,8
    xor esi,esi
    mov eax,2
    syscall
    test eax,eax
    js io
    mov edi,eax
    lea r15,[rsp+16]
readmore:
    lea rdx,[rsp+16+131072]
    sub rdx,r15
    jz limit
    mov rsi,r15
    xor eax,eax
    syscall
    cmp eax,-4
    je readmore
    test eax,eax
    js io
    jz loaded
    add r15,rax
    jmp readmore
loaded:
    call closefd
    lea rbx,[rsp+16]
line:
    cmp rbx,r15
    je unit
    mov rdi,rbx
    mov rcx,r15
    sub rcx,rbx
    mov al,10
    repne scasb
    jne invalid
    mov rbp,rdi
    sub rdi,rbx
    mov rdx,rdi
    lea rsi,[rip+inc1]
    cmp edx,inc2-inc1
    je compare
    lea rsi,[rip+inc2]
    cmp edx,incend-inc2
    jne write
compare:
    mov rcx,rdx
    mov rdi,rbx
    repe cmpsb
    je skip
write:
    mov edi,r13d
    mov rsi,rbx
    mov rdx,rbp
    sub rdx,rbx
    mov eax,1
    syscall
    cmp eax,-4
    je write
    test rax,rax
    jle io
    add rbx,rax
    cmp rbx,rbp
    jb write
skip:
    mov rbx,rbp
    jmp line
joined:
    mov edi,r13d
    call closefd
    jmp advance
failed:
    cmp eax,512
    je invalid
    cmp eax,768
    je limit
io:
    mov edi,1
    jmp exit
invalid:
    mov edi,2
    jmp exit
limit:
    mov edi,3
    jmp exit
done:
    xor edi,edi
exit:
    mov eax,60
    syscall

inc1: .ascii "#include \"puppy.h\"\n"
inc2: .ascii "#include \"../core/puppy.h\"\n"
incend:
work: .asciz "work"
combined: .asciz "work/core.c"
g0: .asciz "g0"
source: .asciz "vendor/genesis/unified/x86_64-linux.hex"
rsource: .asciz "bootstrap/rung.nas3"
psource: .asciz "bootstrap/pilot.rung"
mode: .asciz "a"
opt: .asciz "-o"
coremode: .asciz "--core"
ppsrc: .asciz "bridge/pp.c"
emitsrc: .asciz "bridge/tinycc/emit.c"
imagesrc: .asciz "bridge/tinycc/image.c"
nas: .asciz "work/nas"
rung: .asciz "work/rung"
pilot: .asciz "work/pilot"
a: .asciz "work/a"
b: .asciz "work/b"
c: .asciz "work/c"
pp: .asciz "work/pp"
processed: .asciz "work/processed"
d: .asciz "work/d"
emit: .asciz "work/emit"
img: .asciz "work/image"
u0: .asciz "puppy/core/puppy.h"
u1: .asciz "puppy/core/arena.c"
u2: .asciz "puppy/core/buf.c"
u3: .asciz "puppy/core/diag.c"
u4: .asciz "puppy/core/lex.c"
u5: .asciz "puppy/core/type.c"
u6: .asciz "puppy/core/compile.c"
u7: .asciz "puppy/core/elf.c"
u8: .asciz "puppy/core/main.c"
u9: .asciz "puppy/runtime/mini.c"
units: .quad base+u0-image,base+u1-image,base+u2-image,base+u3-image,base+u4-image,base+u5-image,base+u6-image,base+u7-image,base+u8-image,base+u9-image,0
cmd0: .quad base+g0-image,0
cmd1: .quad base+nas-image,base+mode-image,0
cmd2: .quad base+rung-image,0
cmd3: .quad base+pilot-image,0
cmd4: .quad base+a-image,base+opt-image,base+b-image,base+combined-image,0
cmd5: .quad base+b-image,base+opt-image,base+c-image,base+combined-image,0
cmd6: .quad base+c-image,base+opt-image,base+pp-image,base+ppsrc-image,0
cmd7: .quad base+pp-image,base+coremode-image,base+u1-image,base+u2-image,base+u3-image,base+u4-image,base+u5-image,base+u6-image,base+u7-image,base+u8-image,base+u9-image,0
cmd8: .quad base+c-image,base+opt-image,base+d-image,base+processed-image,0
cmd9: .quad base+d-image,base+opt-image,base+emit-image,base+emitsrc-image,0
cmd10: .quad base+d-image,base+opt-image,base+img-image,base+imagesrc-image,0
flag: .asciz "tcc"
includes: .asciz "-I"
headers: .asciz "headers"
tccsource: .asciz "tinycc/tcc.c"
expanded: .asciz "work/tinycc.i"
assembly: .asciz "work/tinycc.s"
first: .asciz "work/tcc-a"
cmd11: .quad base+pp-image,base+includes-image,base+headers-image,base+tccsource-image,0
cmd12: .quad base+emit-image,0
cmd13: .quad base+img-image,0
# argv, redirected output, input, executable flag or padded size
steps:
.quad base+cmd0-image,base+nas-image,base+source-image,1
.quad base+cmd1-image,base+rung-image,base+rsource-image,4096
.quad base+cmd2-image,base+pilot-image,base+psource-image,1
.quad 1,0,0,0
.quad base+cmd3-image,base+a-image,base+combined-image,1
.quad base+cmd4-image,0,0,0
.quad base+cmd5-image,0,0,0
.quad base+cmd6-image,0,0,0
.quad base+cmd7-image,base+processed-image,0,0
.quad base+cmd8-image,0,0,0
.quad base+cmd9-image,0,0,0
.quad base+cmd10-image,0,0,0
.quad 2,0,0,0
.quad base+cmd11-image,base+expanded-image,0,0
.quad base+cmd12-image,base+assembly-image,base+expanded-image,0
.quad base+cmd13-image,base+first-image,base+assembly-image,1
.quad 0,0,0,0
nccflag: .asciz "ncc"
nccsrc: .asciz "nironcc.c"
ncc: .asciz "work/nironcc"
probe: .asciz "example.c"
program: .asciz "work/example"
compilecc: .quad base+d-image,base+opt-image,base+ncc-image,base+nccsrc-image,0
compileprobe: .quad base+ncc-image,0
runprobe: .quad base+program-image,0
nccsteps:
.quad base+compilecc-image,0,0,0
.quad base+compileprobe-image,base+program-image,base+probe-image,1
.quad base+runprobe-image,0,0,-1
end:
