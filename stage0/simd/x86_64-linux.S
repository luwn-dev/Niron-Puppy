/* G0 SIMD: SSE2 dense HEX blocks, strict scalar fallback. */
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
    sub rsp,4096
    mov bl,-1
    xor ebp,ebp
    mov eax,0x30303030
    movd xmm8,eax
    pshufd xmm8,xmm8,0
    mov eax,0x20202020
    movd xmm9,eax
    pshufd xmm9,xmm9,0
    mov eax,0x61616161
    movd xmm10,eax
    pshufd xmm10,xmm10,0
    mov eax,0x09090909
    movd xmm11,eax
    pshufd xmm11,xmm11,0
    mov eax,0x05050505
    movd xmm12,eax
    pshufd xmm12,xmm12,0
    mov eax,0x0a0a0a0a
    movd xmm13,eax
    pshufd xmm13,xmm13,0
    pcmpeqb xmm14,xmm14
    psrlw xmm14,8
read_block:
    xor eax,eax
    xor edi,edi
    mov rsi,rsp
    mov edx,4096
    syscall
    cmp eax,-4
    je read_block
    test eax,eax
    js io_error
    jz eof
    lea r8,[rsp+rax]
    mov rdi,rsp
    cld
    xor r12d,r12d
    xor r9d,r9d
next_byte:
    cmp rsi,r8
    je flush
    cmp rsi,r9
    jb scalar
    test ebp,ebp
    jnz scalar
    test bl,bl
    jns scalar
    lea rax,[rsi+16]
    cmp rax,r8
    ja scalar
    movdqu xmm0,[rsi]
    movdqa xmm1,xmm0
    psubb xmm1,xmm8
    por xmm0,xmm9
    psubb xmm0,xmm10
    movdqa xmm2,xmm1
    pminub xmm2,xmm11
    pcmpeqb xmm2,xmm1
    movdqa xmm3,xmm0
    pminub xmm3,xmm12
    pcmpeqb xmm3,xmm0
    movdqa xmm4,xmm2
    por xmm4,xmm3
    pmovmskb eax,xmm4
    cmp eax,65535
    jne defer_vector
    pand xmm1,xmm2
    paddb xmm0,xmm13
    pand xmm0,xmm3
    por xmm0,xmm1
    movdqa xmm1,xmm0
    psllw xmm0,4
    psrlw xmm1,8
    por xmm0,xmm1
    pand xmm0,xmm14
    packuswb xmm0,xmm0
    movq [rdi],xmm0
    add rsi,16
    add rdi,8
    jmp next_byte
defer_vector:
    lea r9,[rsi+16]
scalar:
    lodsb
    cmp al,10
    je newline
    test ebp,ebp
    jnz next_byte
    cmp al,35
    je comment
    cmp al,32
    je next_byte
    sub al,9
    cmp al,4
    jbe next_byte
    sub al,39
    cmp al,9
    jbe nibble
    sub al,17
    and al,0xdf
    cmp al,5
    ja invalid
    add al,10
nibble:
    test bl,bl
    jns low
    mov bl,al
    jmp next_byte
low:
    shl bl,4
    or al,bl
    stosb
    mov bl,-1
    jmp next_byte
newline:
    xor ebp,ebp
    jmp next_byte
comment:
    inc ebp
    jmp next_byte
invalid:
    mov r12b,2
flush:
    mov rsi,rsp
    mov rdx,rdi
    sub rdx,rsi
    jz flushed
write_more:
    mov edi,1
    mov eax,edi
    syscall
    cmp eax,-4
    je write_more
    test eax,eax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jnz write_more
flushed:
    test r12d,r12d
    jz read_block
    mov edi,r12d
    jmp finish
eof:
    xor edi,edi
    test bl,bl
    js finish
    mov dil,2
    jmp finish
io_error:
    mov dil,1
finish:
    xor eax,eax
    mov al,60
    syscall
end:
