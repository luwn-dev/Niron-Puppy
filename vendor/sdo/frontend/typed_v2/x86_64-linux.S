/* SPDX-License-Identifier: Apache-2.0 */
/* Restricted native source -> versioned target-neutral typed IR. No hosted runtime or dynamic storage. */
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
    cld
    cmp qword ptr [rsp],1
    jne invalid
    sub rsp,40960
    xor r14d,r14d          # number of initialized locals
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
    lea rbx,[rsp+8192]
    mov qword ptr [rbx],0x3252494e  # NIR2, reserved zero
    add rbx,8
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
statement:
    call skip
    cmp rsi,r15
    je invalid
    cmp byte ptr [rsi],'v'
    je var_statement
    cmp byte ptr [rsi],'l'
    jne yield_statement
    lea rdi,[rip+t_let]
    jmp declaration
var_statement:
    lea rdi,[rip+t_var]
declaration:
    call expect_word
    call identifier
    call lookup
    cmp edx,-1
    jne invalid
    cmp r14d,64
    jae limit
    mov rax,r14
    shl rax,4
    lea rdi,[rsp+4112+rax]
    mov [rdi],r8
    mov [rdi+8],r9
    lea rdi,[rip+t_colon]
    call match
    lea rdi,[rip+t_type]
    call expect_word
    lea rdi,[rip+t_equals]
    call match
    call expression
    mov eax,r14d
    mov cl,4
    call emit
    inc r14d
    jmp statement
yield_statement:
    lea rdi,[rip+t_yield]
    call expect_word
    call expression
    lea rdi,[rip+t_end]
    call match
    call skip
    cmp rsi,r15
    jne invalid
    xor eax,eax
    xor ecx,ecx
    call emit
    lea rsi,[rsp+8192]
    jmp write_more
# Fixed precedence levels: shifts < add/sub < remainder < atom.
expression:
    call sum
shift_loop:
    call skip
    cmp rsi,r15
    je invalid
    mov al,[rsi]
    cmp al,';'
    je expression_done
    mov ecx,7
    cmp al,'<'
    je shift_token
    inc ecx
    cmp al,'>'
    jne invalid
shift_token:
    inc rsi
    cmp rsi,r15
    je invalid
    cmp [rsi],al
    jne invalid
    inc rsi
    push rcx
    call sum
    pop rcx
    xor eax,eax
    call emit
    jmp shift_loop
expression_done:
    inc rsi
    ret
sum:
    call remainder
sum_loop:
    call skip
    cmp rsi,r15
    je level_done
    mov al,[rsi]
    mov ecx,2
    cmp al,'+'
    je sum_token
    inc ecx
    cmp al,'-'
    jne level_done
sum_token:
    inc rsi
    push rcx
    call remainder
    pop rcx
    xor eax,eax
    call emit
    jmp sum_loop
remainder:
    call atom
remainder_loop:
    call skip
    cmp rsi,r15
    je level_done
    cmp byte ptr [rsi],'%'
    jne level_done
    inc rsi
    call atom
    xor eax,eax
    mov cl,6
    call emit
    jmp remainder_loop
level_done:
    ret
atom:
    call skip
    cmp rsi,r15
    je invalid
    mov al,[rsi]
    sub al,'0'
    cmp al,9
    jbe decimal
    call identifier
    call lookup
    cmp edx,-1
    je invalid
    mov eax,edx
    mov cl,5
    jmp emit
# name start r8, length r9. First ASCII letter/_; then ASCII letters/digits/_.
identifier:
    call skip
    cmp rsi,r15
    je invalid
    mov r8,rsi
    mov al,[rsi]
    cmp al,'_'
    je name_advance
    or al,32
    sub al,'a'
    cmp al,25
    ja invalid
name_advance:
    inc rsi
    cmp rsi,r15
    je name_done
    mov al,[rsi]
    cmp al,'_'
    je name_advance
    sub al,'0'
    cmp al,9
    jbe name_advance
    mov al,[rsi]
    or al,32
    sub al,'a'
    cmp al,25
    jbe name_advance
name_done:
    mov r9,rsi
    sub r9,r8
    cmp r9,31
    ja limit
    # Reserve the words present in this grammar. Never read more than the name.
    cmp r9,3
    jne name_four
    cmp word ptr [r8],0x6176  # va
    jne name_let
    cmp byte ptr [r8+2],'r'
    je invalid
name_let:
    cmp word ptr [r8],0x656c
    jne name_u64
    cmp byte ptr [r8+2],'t'
    je invalid
name_u64:
    cmp word ptr [r8],0x3675  # u6
    jne name_ok
    cmp byte ptr [r8+2],'4'
    je invalid
    ret
name_four:
    cmp r9,4
    jne name_five
    mov eax,[r8]
    cmp eax,0x776f6c66 # flow
    je invalid
    cmp eax,0x6e69616d # main
    je invalid
    cmp eax,0x65727570 # pure
    je invalid
    ret
name_five:
    cmp r9,5
    jne name_ok
    cmp dword ptr [r8],0x6c656979 # yiel
    jne name_ok
    cmp byte ptr [r8+4],'d'
    je invalid
name_ok:
    ret
# Search initialized slots only; rdx = index or -1. Calls nest two deep.
lookup:
    xor edx,edx
lookup_next:
    cmp edx,r14d
    je lookup_absent
    mov eax,edx
    shl rax,4
    # r12 is the fixed frame base +4097, independent of call depth.
    lea rdi,[r12+rax+15]
    cmp [rdi+8],r9
    jne lookup_skip
    mov rdi,[rdi]
    xor ecx,ecx
lookup_byte:
    cmp rcx,r9
    je lookup_found
    mov al,[r8+rcx]
    cmp al,[rdi+rcx]
    jne lookup_skip
    inc rcx
    jmp lookup_byte
lookup_skip:
    inc edx
    jmp lookup_next
lookup_absent:
    mov edx,-1
lookup_found:
    ret
# Fixed 10-byte record: op, type u64=1, payload LE64.
emit:
    lea rdx,[r12+40960-4097-10]
    cmp rbx,rdx
    ja limit
    mov [rbx],cl
    mov byte ptr [rbx+1],1
    mov [rbx+2],rax
    add rbx,10
    ret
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
    mov cl,1
    jmp emit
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
t_var: .asciz "var"
t_let: .asciz "let"
t_colon: .asciz ":"
t_equals: .asciz "="
t_end: .asciz "}"
end:
