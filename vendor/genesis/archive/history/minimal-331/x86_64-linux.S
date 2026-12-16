/* Flat ELF64; external assembler only for independent audit. */
.intel_syntax noprefix
.text
image:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x400000 + entry-image, ph-image, 0
.long 0
.short 64,56,1,0,0,0
ph:
.long 1,5
.quad 0,0x400000,0x400000,end-image,end-image,4096
entry:
    sub rsp,16
    mov r12d,-1
    xor r13d,r13d
read_byte:
    xor eax,eax
    xor edi,edi
    mov rsi,rsp
    mov edx,1
    syscall
    cmp rax,-4
    je read_byte
    test rax,rax
    js io_error
    jz eof
    movzx eax,byte ptr [rsp]
    test r13d,r13d
    jz normal
    cmp al,10
    jne read_byte
    xor r13d,r13d
    jmp read_byte
normal:
    cmp al,35
    je comment
    cmp al,32
    je read_byte
    cmp al,9
    jb invalid
    cmp al,13
    jbe read_byte
    sub eax,48
    cmp eax,9
    jbe nibble
    movzx eax,byte ptr [rsp]
    or eax,32
    sub eax,97
    cmp eax,5
    ja invalid
    add eax,10
    jmp nibble
comment:
    mov r13d,1
    jmp read_byte
nibble:
    cmp r12d,-1
    jne low
    mov r12d,eax
    jmp read_byte
low:
    shl r12d,4
    or eax,r12d
    mov byte ptr [rsp],al
    mov r12d,-1
write_byte:
    mov eax,1
    mov edi,1
    mov rsi,rsp
    mov edx,1
    syscall
    cmp rax,-4
    je write_byte
    cmp rax,1
    jne io_error
    jmp read_byte
eof:
    cmp r12d,-1
    jne invalid
    xor edi,edi
    jmp finish
io_error:
    mov edi,1
    jmp finish
invalid:
    mov edi,2
finish:
    mov eax,60
    syscall
end:
