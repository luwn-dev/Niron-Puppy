/* V1: finite packed-byte conflict certificate checker. */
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
    sub rsp,2080
    mov rbx,rsp
    lea rsi,[rbx+2048]
    mov edx,32
    call read_exact
    mov r12,[rbx+2048] # N
    mov r13,[rbx+2056] # W
    mov r14,[rbx+2072] # events
    test r12,r12
    jz invalid
    test r13,r13
    jz invalid
    cmp r13,64
    ja invalid
    cmp r14,64
    ja limit
    mov rax,r12
    mul r13
    test rdx,rdx
    jnz limit
    mov rdx,rax
    shr rax,3
    and edx,7
    cmp edx,1
    sbb rax,-1
    cmp rax,[rbx+2064]
    jne invalid
    xor r15d,r15d
    mov ebp,1
next:
    cmp r15,r14
    je eof
    lea rsi,[rbx+2048]
    mov edx,32
    call read_exact
    mov rax,[rbx+2048]
    lea rdx,[rbp-1]
    not rdx
    test rax,rdx
    jnz invalid
    xor r8d,r8d
closure:
    test rax,rax
    jz closed
    bsf rcx,rax
    shl rcx,5
    or r8,[rbx+rcx]
    lea rdx,[rax-1]
    and rax,rdx
    jmp closure
closed:
    mov rdx,[rbx+2056] # 0 join, 1 read, 2 write
    mov r9,[rbx+2064] # first element
    mov r10,[rbx+2072] # element count
    test rdx,rdx
    jnz access
    or r9,r10
    jnz invalid
    jmp remember
access:
    cmp rdx,2
    ja invalid
    test r10,r10
    jz invalid
    add r10,r9
    jc invalid
    cmp r10,r12
    ja invalid
    # Product is bounded by validated N*W.
    imul r9,r13
    shr r9,3
    imul r10,r13
    mov rax,r10
    shr r10,3
    and eax,7
    cmp eax,1
    sbb r10,-1
    # Check every prior conflicting physical byte range.
    mov rdi,rbx
    mov esi,1
prior:
    cmp rsi,rbp
    je remember
    test r8,rsi
    jnz advance_prior
    cmp qword ptr [rdi+24],0
    je advance_prior
    mov rax,[rdi+24]
    or rax,rdx
    cmp rax,1
    je advance_prior # both read
    cmp r9,[rdi+16]
    jae advance_prior
    cmp r10,[rdi+8]
    jbe advance_prior
    jmp invalid
advance_prior:
    add rdi,32
    shl rsi,1
    jmp prior
remember:
    mov rax,r15
    shl rax,5
    lea rdi,[rbx+rax]
    or r8,rbp
    mov [rdi],r8
    mov [rdi+8],r9
    mov [rdi+16],r10
    mov [rdi+24],rdx
    shl rbp,1
    inc r15
    jmp next
eof:
    lea rsi,[rbx+2048]
    mov edx,1
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je eof
    test rax,rax
    js io_error
    jnz invalid
    xor edi,edi
    jmp finish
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
end:
