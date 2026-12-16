/* G0 Fast: strict HEX, 4096-byte in-place read/decoded-output buffer. */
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
    or ebx,-1
    xor ebp,ebp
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
    mov r8,rsp
    lea r9,[rsp+rax]
    mov r10,rsp
    xor r12d,r12d
next_byte:
    cmp r8,r9
    je flush
    mov al,[r8]
    inc r8
    cmp al,10
    je newline
    test ebp,ebp
    jnz next_byte
    cmp al,35
    je comment
    cmp al,32
    je next_byte
    cmp al,9
    jb invalid
    cmp al,13
    jbe next_byte
    sub al,48
    cmp al,9
    jbe nibble
    sub al,17
    and al,0xdf
    cmp al,5
    ja invalid
    add al,10
nibble:
    test ebx,ebx
    jns low
    movzx ebx,al
    jmp next_byte
low:
    shl ebx,4
    or al,bl
    mov [r10],al
    inc r10
    or ebx,-1
    jmp next_byte
newline:
    xor ebp,ebp
    jmp next_byte
comment:
    inc ebp
    jmp next_byte
invalid:
    mov r12d,2
flush:
    mov rsi,rsp
    mov rdx,r10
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
    test ebx,ebx
    js finish
    mov edi,2
    jmp finish
io_error:
    mov edi,1
finish:
    mov eax,60
    syscall
end:
