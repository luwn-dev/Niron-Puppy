/* Native checked streaming layout planner (Linux x86-64). */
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
    sub rsp,16
    xor r12d,r12d
    push 8
    pop rdx
    call read_exact
    test eax,eax
    jz invalid
    mov r13,[rsp]
next:
    mov dl,16
    call read_exact
    test eax,eax
    jz done
    mov r8,[rsp+8]
    test r8,r8
    jz invalid
    lea r9,[r8-1]
    test r8,r9
    jnz invalid
    mov rax,r12
    add rax,r9
    jc limit
    not r9
    and rax,r9
    mov r12,rax
    add r12,[rsp]
    jc limit
    cmp r12,r13
    ja limit
    mov [rsp],rax
    call write_word
    jmp next
done:
    mov [rsp],r12
    call write_word
    xor edi,edi
    jmp finish
/* Caller buffer starts above return address. EAX=1 record, 0 clean EOF. */
read_exact:
    lea rsi,[rsp+8]
    mov r10,rdx
read_more:
    xor eax,eax
    xor edi,edi
    syscall
    cmp eax,-4
    je read_more
    test eax,eax
    js io_error
    jz eof
    add rsi,rax
    sub rdx,rax
    jnz read_more
    mov al,1
    ret
eof:
    cmp rdx,r10
    jne invalid
    ret
write_word:
    lea rsi,[rsp+8]
    mov dl,8
write_more:
    mov dil,1
    mov eax,edi
    syscall
    cmp eax,-4
    je write_more
    test eax,eax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jnz write_more
    ret
invalid:
    mov dil,2
    jmp finish
limit:
    mov dil,3
    jmp finish
io_error:
    mov dil,1
finish:
    mov eax,60
    syscall
end:
