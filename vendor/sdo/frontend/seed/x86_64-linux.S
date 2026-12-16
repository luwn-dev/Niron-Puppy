/* SPDX-License-Identifier: Apache-2.0 */
/* Restricted native source -> D1 IR. No hosted runtime or dynamic storage. */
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
    cmp qword ptr [rsp],2
    jne invalid
    mov rax,[rsp+16]
    movzx r14d,byte ptr [rax]
    cmp r14d,'x'
    je setup
    cmp r14d,'a'
    jne invalid
setup:
    cmp byte ptr [rax+1],0
    jne invalid
    sub rsp,24576
    mov r15,rsp
    lea r12,[rsp+4097]
read_more:
    xor eax,eax
    xor edi,edi
    mov rsi,r15
    mov rdx,r12
    sub rdx,r15
    syscall
    cmp rax,-4
    je read_more
    test rax,rax
    js io_error
    jz parse
    add r15,rax
    cmp r15,r12
    je limit
    jmp read_more
parse:
    mov rsi,rsp
    mov rbx,r12
    mov [rbx],r14b
    mov qword ptr [rbx+1],0      # no operand spills in this grammar
    add rbx,9
    lea rdi,[rip+t_flow]
    call expect_word
    lea rdi,[rip+t_main]
    call expect_word
    lea rdi,[rip+t_open]
    call match
    lea rdi,[rip+t_close]
    call match
    lea rdi,[rip+t_arrow]
    call match
    lea rdi,[rip+t_type]
    call expect_word
    lea rdi,[rip+t_pure]
    call expect_word
    lea rdi,[rip+t_brace]
    call match
    lea rdi,[rip+t_yield]
    call expect_word
    call decimal
expression:
    call skip
    cmp rsi,r15
    je invalid
    mov al,[rsi]
    inc rsi
    cmp al,';'
    je finish_expression
    mov r13b,2
    cmp al,'+'
    je operand
    inc r13b
    cmp al,'-'
    jne invalid
operand:
    call decimal
    mov [rbx],r13b
    inc rbx
    jmp expression
finish_expression:
    lea rdi,[rip+t_end]
    call match
    call skip
    cmp rsi,r15
    jne invalid
    mov byte ptr [rbx],0
    inc rbx
    # decimal reserves space for the constant, operator and terminal byte.
    lea rax,[rsp+24576]
    cmp rbx,rax
    ja limit
    mov rsi,r12
write_more:
    mov rdx,rbx
    sub rdx,rsi
    jz ok
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_more
    test rax,rax
    jle io_error
    add rsi,rax
    jmp write_more
# skip ASCII whitespace and // line comments; never read past r15
skip:
    cmp rsi,r15
    je skipped
    mov al,[rsi]
    cmp al,32
    je skip_one
    sub al,9
    cmp al,4
    jbe skip_one
    cmp byte ptr [rsi],'/'
    jne skipped
    lea rax,[rsi+1]
    cmp rax,r15
    jae skipped
    cmp byte ptr [rax],'/'
    jne skipped
    add rsi,2
comment:
    cmp rsi,r15
    je skipped
    cmp byte ptr [rsi],10
    je skip_one
    inc rsi
    jmp comment
skip_one:
    inc rsi
    jmp skip
skipped:
    ret
# match literal punctuation or keyword; exact EOF checked by caller
match:
    call skip
match_loop:
    mov al,[rdi]
    test al,al
    jz matched
    cmp rsi,r15
    je invalid
    cmp al,[rsi]
    jne invalid
    inc rsi
    inc rdi
    jmp match_loop
matched:
    ret
# Reject a keyword prefix followed by an identifier continuation.
expect_word:
    call match
    cmp rsi,r15
    je matched
    mov al,[rsi]
    cmp al,'_'
    je invalid
    sub al,'0'
    cmp al,9
    jbe invalid
    mov al,[rsi]
    or al,32
    sub al,'a'
    cmp al,25
    jbe invalid
    ret
decimal:
    call skip
    cmp rsi,r15
    je invalid
    movzx ecx,byte ptr [rsi]
    sub ecx,'0'
    cmp ecx,9
    ja invalid
    xor eax,eax
    mov r8d,10
digit_loop:
    mul r8
    test rdx,rdx
    jnz invalid
    add rax,rcx
    jc invalid
    inc rsi
    cmp rsi,r15
    je digit_done
    movzx ecx,byte ptr [rsi]
    sub ecx,'0'
    cmp ecx,9
    jbe digit_loop
digit_done:
    # Reserve 9-byte constant, one following operator, and final end.
    lea rdx,[r12+24576-4097-11]  # end of fixed frame minus reservation
    cmp rbx,rdx
    ja limit
    mov byte ptr [rbx],1
    mov [rbx+1],rax
    add rbx,9
    ret
ok:
    xor edi,edi
    jmp exit
io_error:
    mov edi,1
    jmp exit
invalid:
    mov edi,2
    jmp exit
limit:
    mov edi,3
exit:
    mov eax,60
    syscall
t_flow: .asciz "flow"
t_main: .asciz "main"
t_open: .asciz "("
t_close: .asciz ")"
t_arrow: .asciz "->"
t_type: .asciz "u64"
t_pure: .asciz "pure"
t_brace: .asciz "{"
t_yield: .asciz "yield"
t_end: .asciz "}"
end:
