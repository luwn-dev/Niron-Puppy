/* Experimental G0 HEX+LF: only ASCII hexadecimal digits and LF. */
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
    push rax
    mov rsi,rsp
    push 1
    pop rdx
    mov bl,-1
read_byte:
    xor eax,eax
    xor edi,edi
    syscall
    cmp eax,-4
    je read_byte
    test eax,eax
    js io_error
    jz eof
    mov al,[rsi]
    cmp al,10
    je read_byte
    sub al,48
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
    jmp read_byte
low:
    shl bl,4
    or al,bl
    mov [rsi],al
    mov bl,-1
write_byte:
    mov eax,edx
    mov edi,edx
    syscall
    cmp eax,-4
    je write_byte
    cmp eax,edx
    jne io_error
    jmp read_byte
eof:
    test bl,bl
    jns invalid
    xor edi,edi
    jmp finish
io_error:
    mov edi,edx
    jmp finish
invalid:
    push 2
    pop rdi
finish:
    push 60
    pop rax
    syscall
end:
