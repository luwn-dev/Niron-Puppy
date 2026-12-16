/* R0: fold closed pure D1 u64 IR; output canonical constant-only binary IR. */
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
    sub rsp,65568
    mov rbx,rsp
    lea r12,[rbx+32]
    lea r13,[r12+65536]
    mov edx,9
    call read_exact
    movzx eax,byte ptr [rbx]
    cmp al,'x'
    je save_target
    cmp al,'a'
    jne invalid
save_target:
    mov [rbx+16],al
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
    lea rdx,[rbx+48]
    cmp r12,rdx
    jb invalid
    sub r12,8
    mov rdx,[r12]
    cmp eax,2
    je add_op
    cmp eax,3
    je sub_op
    cmp eax,4
    je xor_op
    cmp eax,5
    je and_op
    or [r12-8],rdx
    jmp next
add_op:
    add [r12-8],rdx
    jmp next
sub_op:
    sub [r12-8],rdx
    jmp next
xor_op:
    xor [r12-8],rdx
    jmp next
and_op:
    and [r12-8],rdx
    jmp next
constant:
    cmp r12,r13
    je limit
    mov edx,8
    call read_exact
    mov rax,[rbx]
    mov [r12],rax
    add r12,8
    jmp next
finish_ir:
    lea rax,[rbx+40]
    cmp r12,rax
    jne invalid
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
    mov al,[rbx+16]
    mov [rbx],al
    mov qword ptr [rbx+1],0 # folded leaf requires zero operand stack
    mov byte ptr [rbx+9],1
    mov rax,[rbx+32]
    mov [rbx+10],rax
    mov byte ptr [rbx+18],0
    mov rsi,rbx
    mov edx,19
write_more:
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_more
    test rax,rax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jnz write_more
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
end:
