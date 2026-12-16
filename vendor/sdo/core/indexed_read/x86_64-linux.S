.intel_syntax noprefix
.text
image:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x400000+entry-image,64,0
.long 0
.short 64,56,1,0,0,0
.long 1,5
.quad 0,0x400000,0x400000,end-image,end-image,4096
entry:
    sub rsp,144
    cld
    mov rbx,rsp
    mov rsi,rbx
    mov edx,41
read_exact:
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je read_exact
    test rax,rax
    js io_error
    jz invalid
    add rsi,rax
    sub rdx,rax
    jnz read_exact
    movzx r14d,byte ptr [rbx]
    cmp r14b,'x'
    je domain
    cmp r14b,'w'
    je domain
    cmp r14b,'a'
    jne invalid
domain:
    mov rax,[rbx+1]
    test rax,rax
    jz invalid
    cmp rax,[rbx+9]
    jne invalid
    mov r12,[rbx+17]
    mov r13,[rbx+25]
    test r12,r12
    jz invalid
    test r13,r13
    jz invalid
    cmp r13,64
    ja invalid
    mov rax,r12
    mul r13
    test rdx,rdx
    jnz limit
    mov rdx,rax
    shr rax,3
    and edx,7
    cmp edx,1
    sbb rax,-1
    cmp rax,[rbx+33]
    jne invalid
    lea rsi,[rbx+41]
    mov edx,1
eof:
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je eof
    test rax,rax
    js io_error
    jnz invalid
    lea rdi,[rbx+48]
    cmp r14b,'a'
    je arm
    lea rsi,[rip+x_template]
    mov ecx,x_end-x_template
    rep movsb
    mov [rbx+48+8],r12
    mov [rbx+48+23],r13d
    cmp r14b,'w'
    jne x_ready
    mov dword ptr [rbx+48],0x49c88949
    mov word ptr [rbx+52],0xd189
x_ready:
    mov edx,x_end-x_template
    jmp output
arm:
    lea rsi,[rip+a_template]
    mov ecx,a_end-a_template
    rep movsb
    mov [rbx+48+80],r12
    mov eax,r13d
    shl eax,5
    or eax,0xd2800003
    mov [rbx+48+12],eax
    mov edx,a_end-a_template
output:
    lea rsi,[rbx+48]
write_all:
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_all
    test rax,rax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jnz write_all
    xor edi,edi
    jmp finish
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
x_template:
.byte 0x49,0x89,0xf8,0x49,0x89,0xf1,0x49,0xba,0,0,0,0,0,0,0,0
.byte 0x4d,0x39,0xd1,0x73,0x3b,0x41,0xba,0,0,0,0,0x4c,0x89,0xca
.byte 0x49,0x0f,0xaf,0xd2,0x4c,0x01,0xd2,0x45,0x31,0xc9,0x48,0xff,0xca
.byte 0x48,0x89,0xd0,0x48,0xc1,0xe8,0x03,0x41,0x0f,0xb6,0x04,0x00,0x89,0xd1
.byte 0x83,0xe1,0x07,0xd3,0xe8,0x83,0xe0,0x01,0x49,0xd1,0xe1,0x49,0x09,0xc1
.byte 0x49,0xff,0xca,0x75,0xdc,0x4c,0x89,0xc8,0xc3,0x0f,0x0b
x_end:
a_template:
.long 0x58000282,0xeb02003f,0x54000202,0xd2800023,0x9b037c24
.long 0x8b030084,0xd2800005,0xd1000484,0xd343fc86,0x38666806
.long 0x92400887,0x9ac724c6,0x924000c6,0xaa0504c5,0xf1000463
.long 0x54ffff01,0xaa0503e0,0xd65f03c0,0xd4200000,0xd503201f
.quad 0
a_end:
end:
