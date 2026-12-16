/* Native Crystal flat-image packer. GNU as is an independent audit tool. */
.intel_syntax noprefix
.text
image:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x400000+entry-image,ph-image,0
.long 0
.short 64,56,1,0,0,0
ph:
.long 1,5
.quad 0,0x400000,0x400000,end-image,end-image,4096
entry:
    sub rsp,66032
    cld
    mov r15,rsp
mode_read:
    xor eax,eax
    xor edi,edi
    mov rsi,r15
    mov edx,1
    syscall
    cmp rax,-4
    je mode_read
    cmp rax,1
    jne mode_error
    movzx r12d,byte ptr [r15]
    cmp r12b,'x'
    je read_init
    cmp r12b,'a'
    je read_init
    cmp r12b,'w'
    jne invalid
read_init:
    xor r13d,r13d
read_more:
    mov edx,65501
    sub rdx,r13
    jz limit
    lea rsi,[r15+r13+512]
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je read_more
    test rax,rax
    js io_error
    jz build
    add r13,rax
    jmp read_more
build:
    test r13,r13
    jz invalid
    cmp r12b,'w'
    je pe
    lea r14,[rip+stub_x]
    mov ebx,stub_x_end-stub_x
    cmp r12b,'a'
    jne elf
    test r13b,3
    jnz invalid
    lea r14,[rip+stub_a]
    mov ebx,stub_a_end-stub_a
elf:
    lea rsi,[rip+elf_template]
    mov rdi,r15
    mov ecx,120
    rep movsb
    lea rax,[r13+rbx+120]
    mov [r15+96],rax
    mov [r15+104],rax
    cmp r12b,'a'
    jne elf_write
    mov word ptr [r15+18],183
    mov qword ptr [r15+112],65536
elf_write:
    mov rsi,r15
    mov edx,120
    call write_all
    jmp body
pe:
    lea r14,[rip+stub_w]
    mov ebx,stub_w_end-stub_w
    lea rsi,[rip+pe_template]
    mov rdi,r15
    mov ecx,512
    rep movsb
    lea eax,[r13+rbx]
    mov [r15+0x190],eax
    mov ebp,eax
    add ebp,4095
    and ebp,-4096
    add ebp,0x1000
    sub ebp,0x11000 # delta from template import RVA
    add dword ptr [r15+0x1bc],ebp
    add dword ptr [r15+0xd0],ebp
    add dword ptr [r15+0x110],ebp
    add dword ptr [r15+0x168],ebp
    add eax,511
    and eax,-512
    mov [r15+0x9c],eax
    mov [r15+0x198],eax
    add eax,512
    mov [r15+0x1c4],eax
    mov rsi,r15
    mov edx,512
    call write_all
    mov rsi,r14
    mov rdi,r15
    mov ecx,19
    rep movsb
    add dword ptr [r15+13],ebp
    mov r14,r15
body:
    mov rsi,r14
    mov rdx,rbx
    call write_all
    lea rsi,[r15+512]
    mov rdx,r13
    call write_all
    cmp r12b,'w'
    jne success
    lea edx,[r13+rbx]
    neg edx
    and edx,511
    lea rsi,[rip+zeros]
    call write_all
    lea rsi,[rip+imports]
    mov rdi,r15
    mov ecx,512
    rep movsb
    add dword ptr [r15],ebp
    add dword ptr [r15+12],ebp
    add dword ptr [r15+16],ebp
    add dword ptr [r15+40],ebp
    add dword ptr [r15+56],ebp
    mov rsi,r15
    mov edx,512
    call write_all
success:
    xor edi,edi
    jmp finish
mode_error:
    test rax,rax
    js io_error
invalid:
    mov edi,2
    jmp finish
limit:
    mov edi,3
    jmp finish
io_error:
    mov edi,1
finish:
    mov eax,60
    syscall
write_all:
    test rdx,rdx
    jz written
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_all
    test rax,rax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jmp write_all
written:
    ret
stub_x:
    .byte 0xe8,9,0,0,0,0x89,0xc7,0xb8,60,0,0,0,0x0f,0x05
stub_x_end:
stub_a:
    .long 0x94000003,0xd2800ba8,0xd4000001
stub_a_end:
stub_w:
    .byte 0x48,0x83,0xec,0x28,0xe8,10,0,0,0,0x89,0xc1,0xff,0x15
    .long 0x11038-0x1011
    .byte 0x0f,0x0b
stub_w_end:
elf_template:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x400078,64,0
.long 0
.short 64,56,1,0,0,0
.long 1,5
.quad 0,0x400000,0x400000,0,0,4096
pe_template:
.short 0x5a4d
.zero 0x3c-(.-pe_template)
.long 0x80
.zero 0x80-(.-pe_template)
.long 0x4550
.short 0x8664,2
.long 0,0,0
.short 240,0x23
.short 0x20b
.byte 0,0
.long 0,512,0
.long 0x1000,0x1000
.quad 0x140000000
.long 0x1000,512
.short 6,0,0,0,6,0
.long 0,0x12000,512,0
.short 3,0x100
.quad 0x100000,0x1000,0x100000,0x1000
.long 0,16
.quad 0
.long 0x11000,40
.zero 80
.long 0x11038,16
.zero 24
.ascii ".text\0\0\0"
.long 0,0x1000,0,512,0,0
.short 0,0
.long 0x60000020
.ascii ".idata\0\0"
.long 512,0x11000,512,0,0,0
.short 0,0
.long 0xc0000040
.zero 512-(.-pe_template)
imports:
.long 0x11028,0,0,0x11048,0x11038
.zero 20
.quad 0x11056,0,0x11056,0
.asciz "KERNEL32.dll"
.byte 0
.short 0
.asciz "ExitProcess"
.zero 512-(.-imports)
zeros:
.zero 512
end:
