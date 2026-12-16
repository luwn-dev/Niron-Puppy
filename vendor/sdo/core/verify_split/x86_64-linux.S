/* V4: structured branch and linear split/merge certificate checker. */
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
/* descriptors 64*24, branch frames 64*24, input 32. */
entry:
    sub rsp,3104
    mov rbx,rsp
    lea rsi,[rbx+3072]
    mov edx,32
    call read_exact
    mov r12,[rbx+3072]
    mov r13,[rbx+3080]
    mov r14,[rbx+3088]
    test r12,r12
    jz invalid
    test r13,r13
    jz invalid
    cmp r13,64
    ja invalid
    test r14,r14
    jz invalid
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
    cmp rax,[rbx+3096]
    jne invalid
    xor r15d,r15d
    mov rbp,rbx
nodes:
    lea rsi,[rbx+3072]
    mov edx,24
    call read_exact
    mov r8,[rbx+3072]
    mov r9,[rbx+3080]
    mov r10,[rbx+3088]
    test r10,r10
    jz invalid
    test r15,r15
    jnz child
    or r8,r9
    jnz invalid
    cmp r10,r12
    jne invalid
    jmp save_node
child:
    cmp r8,r15
    jae invalid
    imul rax,r8,24
    lea rdi,[rbx+rax]
    cmp r9,[rdi+8]
    jb invalid
    cmp r10,[rdi+16]
    jae invalid
    mov rax,r9
    add rax,r10
    jc invalid
    mov rdx,[rdi+8]
    add rdx,[rdi+16]
    cmp rax,rdx
    ja invalid
save_node:
    mov [rbp],r8
    mov [rbp+8],r9
    mov [rbp+16],r10
    add rbp,24
    inc r15
    cmp r15,r14
    jb nodes
    xor r15d,r15d
    xor ebp,ebp
next:
    lea rsi,[rbx+3072]
    mov edx,1
    call read_optional
    test eax,eax
    jz eof
    lea rsi,[rbx+3073]
    mov edx,31
    call read_exact
    mov rax,[rbx+3072]
    mov r8,[rbx+3080]
    mov r9,[rbx+3088]
    mov r10,[rbx+3096]
    cmp rax,1
    je acquire
    cmp rax,2
    je release
    cmp rax,3
    je split_merge
    cmp rax,4
    je split_merge
    cmp rax,5
    je access
    cmp rax,6
    je branch
    cmp rax,7
    je otherwise
    cmp rax,8
    je join
    jmp invalid
acquire:
    or r8,r9
    or r8,r10
    or r8,r15
    jnz invalid
    mov r15d,1
    jmp next
release:
    or r8,r9
    or r8,r10
    jnz invalid
    cmp r15,1
    jne invalid
    xor r15d,r15d
    jmp next
split_merge:
    cmp r8,r14
    jae invalid
    cmp r9,r14
    jae invalid
    cmp r10,r14
    jae invalid
    cmp r8,r9
    jae invalid
    cmp r8,r10
    jae invalid
    cmp r9,r10
    je invalid
    imul rdx,r8,24
    lea rsi,[rbx+rdx]
    imul rdx,r9,24
    lea rdi,[rbx+rdx]
    imul rdx,r10,24
    lea r11,[rbx+rdx]
    cmp [rdi],r8
    jne invalid
    cmp [r11],r8
    jne invalid
    mov rdx,[rsi+8]
    cmp [rdi+8],rdx
    jne invalid
    add rdx,[rdi+16]
    cmp [r11+8],rdx
    jne invalid
    imul rdx,r13
    test dl,7
    jnz invalid
    mov rdx,[rdi+16]
    add rdx,[r11+16]
    jc invalid
    cmp rdx,[rsi+16]
    jne invalid
    mov ecx,r8d
    mov edx,1
    shl rdx,cl
    mov ecx,r9d
    mov edi,1
    shl rdi,cl
    mov ecx,r10d
    mov esi,1
    shl rsi,cl
    or rdi,rsi
    cmp eax,3
    je split
    xchg rdx,rdi
split:
    mov rcx,r15
    and rcx,rdx
    cmp rcx,rdx
    jne invalid
    test r15,rdi
    jnz invalid
    xor r15,rdx
    or r15,rdi
    jmp next
access:
    cmp r8,r14
    jae invalid
    bt r15,r8
    jnc invalid
    test r10,r10
    jz invalid
    add r9,r10
    jc invalid
    imul rax,r8,24
    cmp r9,[rbx+rax+16]
    ja invalid
    jmp next
branch:
    or r8,r9
    or r8,r10
    jnz invalid
    cmp rbp,64
    jae limit
    imul rax,rbp,24
    lea rdi,[rbx+1536+rax]
    mov [rdi],r15
    mov qword ptr [rdi+16],0
    inc rbp
    jmp next
otherwise:
    or r8,r9
    or r8,r10
    jnz invalid
    test rbp,rbp
    jz invalid
    imul rax,rbp,24
    lea rdi,[rbx+1512+rax]
    cmp qword ptr [rdi+16],0
    jne invalid
    mov [rdi+8],r15
    mov r15,[rdi]
    mov qword ptr [rdi+16],1
    jmp next
join:
    or r8,r9
    or r8,r10
    jnz invalid
    test rbp,rbp
    jz invalid
    dec rbp
    imul rax,rbp,24
    lea rdi,[rbx+1536+rax]
    cmp qword ptr [rdi+16],1
    jne invalid
    cmp r15,[rdi+8]
    jne invalid
    jmp next
eof:
    or rbp,r15
    jnz invalid
    xor edi,edi
    jmp finish
read_optional:
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je read_optional
    test rax,rax
    js io_error
    ret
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
