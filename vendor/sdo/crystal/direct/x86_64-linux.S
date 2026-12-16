/* Native binary u64 stack IR -> machine code. GNU as is audit only. */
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
    sub rsp,65536
    cld
    mov rbx,rsp
    lea r12,[rbx+16]
    lea r13,[r12+65500]
    xor r14d,r14d
    mov edx,9
    call read_exact
    movzx r15d,byte ptr [rbx]
    mov rbp,[rbx+1]
    shr rbp,3
    cmp r15b,'x'
    je next
    cmp r15b,'a'
    jne invalid
    shr rbp,1
next:
    mov edx,1
    call read_exact
    movzx eax,byte ptr [rbx]
    test eax,eax
    jz finish_ir
    cmp eax,1
    je constant
    cmp eax,6
    ja invalid
    cmp r14,2
    jb invalid
    dec r14
    sub eax,2
    cmp r15b,'a'
    je arm_bin
    lea rdx,[r12+6]
    cmp rdx,r13
    ja limit
    lea rsi,[rip+xops]
    mov word ptr [r12],0x5859
    mov byte ptr [r12+2],0x48
    mov al,[rsi+rax]
    mov [r12+3],al
    mov word ptr [r12+4],0x50c8
    mov r12,rdx
    jmp next
arm_bin:
    lea rdx,[r12+16]
    cmp rdx,r13
    ja limit
    lea rsi,[rip+aops]
    mov dword ptr [r12],0xf84107e1
    mov dword ptr [r12+4],0xf84107e0
    mov eax,[rsi+rax*4]
    mov [r12+8],eax
    mov dword ptr [r12+12],0xf81f0fe0
    mov r12,rdx
    jmp next
constant:
    inc r14
    cmp r14,rbp
    ja limit
    mov edx,8
    call read_exact
    mov rax,[rbx]
    cmp r15b,'a'
    je arm_const
    lea rdx,[r12+11]
    cmp rdx,r13
    ja limit
    mov word ptr [r12],0xb848
    mov [r12+2],rax
    mov byte ptr [r12+10],0x50
    mov r12,rdx
    jmp next
arm_const:
    lea rdx,[r12+20]
    cmp rdx,r13
    ja limit
    mov ecx,0xd2800000
    mov edi,4
arm_chunk:
    movzx esi,ax
    shl esi,5
    or esi,ecx
    mov [r12],esi
    add r12,4
    shr rax,16
    test ecx,0x20000000
    jnz arm_next
    mov ecx,0xf2a00000
    jmp arm_step
arm_next:
    add ecx,0x200000
arm_step:
    dec edi
    jnz arm_chunk
    mov dword ptr [r12],0xf81f0fe0
    add r12,4
    jmp next
finish_ir:
    cmp r14,1
    jne invalid
    cmp r15b,'a'
    je arm_ret
    lea rdx,[r12+2]
    cmp rdx,r13
    ja limit
    mov word ptr [r12],0xc358
    mov r12,rdx
    jmp eof
arm_ret:
    lea rdx,[r12+8]
    cmp rdx,r13
    ja limit
    mov dword ptr [r12],0xf84107e0
    mov dword ptr [r12+4],0xd65f03c0
    mov r12,rdx
eof:
    mov rsi,rbx
    mov edx,1
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je eof
    test rax,rax
    js io_error
    jnz invalid
    lea rsi,[rbx+16]
    mov rdx,r12
    sub rdx,rsi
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
read_exact:
    mov rsi,rbx
read_more:
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je read_more
    test rax,rax
    js io_error
    jz invalid
    add rsi,rax
    sub rdx,rax
    jnz read_more
    ret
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
xops: .byte 0x01,0x29,0x31,0x21,0x09
aops: .long 0x8b010000,0xcb010000,0xca010000,0x8a010000,0xaa010000
end:
