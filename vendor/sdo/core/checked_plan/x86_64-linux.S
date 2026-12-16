/* V2: verify and directly lower a finite packed topos operation plan. */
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
    sub rsp,6088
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
    cmp rax,[rbx+2064]
    jne invalid
    cmp rax,4096
    ja limit
    lea r11,[rbx+2080] # output cursor
    mov [rbx+6080],r11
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
    mov r9,[rbx+2064] # index
    mov r10,[rbx+2072] # constant value (write) or zero
    lea rax,[r15+1]
    cmp rax,r14
    jne nonfinal
    cmp rdx,1
    jne invalid
    jmp access
nonfinal:
    cmp rdx,1
    je invalid
    test rdx,rdx
    jnz access
    or r9,r10
    jnz invalid
    jmp remember
access:
    cmp rdx,2
    ja invalid
    cmp r9,r12
    jae invalid
    cmp rdx,1
    jne check_value
    test r10,r10
    jnz invalid
    jmp footprint
check_value:
    cmp r13,64
    je footprint
    mov rax,r10
    mov ecx,r13d
    shr rax,cl
    test rax,rax
    jnz invalid
footprint:
    imul r9,r13
    lea r10,[r9+r13]
    shr r9,3
    mov rax,r10
    shr r10,3
    and eax,7
    cmp eax,1
    sbb r10,-1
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
    je advance_prior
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
    # The same checked record drives emission, no caller-supplied code.
    test rdx,rdx
    jz advance_event
    mov rdi,[rbx+6080]
    mov r9,[rbx+2064]
    imul r9,r13
    mov r10,r13
    cmp rdx,1
    je emit_read
    mov r8,[rbx+2072]
write_bit:
    lea rax,[rdi+7]
    lea rcx,[rbx+6080]
    cmp rax,rcx
    ja limit
    mov rax,r9
    shr rax,3
    mov [rdi+2],eax
    mov ecx,r9d
    and ecx,7
    mov eax,1
    shl eax,cl
    test r8b,1
    jnz set_bit
    not eax
    mov word ptr [rdi],0xa680 # AND byte [rsi+disp32],imm8
    jmp write_imm
set_bit:
    mov word ptr [rdi],0x8e80 # OR byte [rsi+disp32],imm8
write_imm:
    mov [rdi+6],al
    add rdi,7
    shr r8,1
    inc r9
    dec r10
    jnz write_bit
    jmp save_cursor
emit_read:
    lea rax,[rdi+3]
    lea rcx,[rbx+6080]
    cmp rax,rcx
    ja limit
    mov word ptr [rdi],0xc031
    add rdi,2
    add r9,r13
read_bit:
    lea rax,[rdi+19]
    cmp rax,rcx
    ja limit
    dec r9
    mov rax,r9
    shr rax,3
    mov word ptr [rdi],0xb60f
    mov byte ptr [rdi+2],0x8e # MOVZX ECX,[RSI+disp32]
    mov [rdi+3],eax
    mov word ptr [rdi+7],0xe9c1 # SHR ECX,imm8
    mov eax,r9d
    and eax,7
    mov [rdi+9],al
    # 83 e1 01 48 d1 e0 48 09 c8
    mov dword ptr [rdi+10],0x4801e183
    mov dword ptr [rdi+14],0x0948e0d1
    mov byte ptr [rdi+18],0xc8
    add rdi,19
    dec r10
    jnz read_bit
    cmp rdi,rcx
    jae limit
    mov byte ptr [rdi],0xc3
    inc rdi
save_cursor:
    mov [rbx+6080],rdi
advance_event:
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
    lea rsi,[rbx+2080]
    mov rdx,[rbx+6080]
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
