/* SPDX-License-Identifier: Apache-2.0 */
/* Verify & fold the closed NIR1 typed IR into the existing D1 protocol. */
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
    cmp r14b,'x'
    je target
    cmp r14b,'a'
    jne invalid
target:
    cmp byte ptr [rax+1],0
    jne invalid
    sub rsp,36864
    mov r15,rsp
    lea r12,[rsp+32769]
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
    lea rax,[rsi+8]
    cmp rax,r15
    ja invalid
    cmp qword ptr [rsi],0x3252494e # NIR2 with reserved zero
    jne invalid
    add rsi,8
    xor ebx,ebx   # value stack depth
    xor ebp,ebp   # bound locals
    lea r8,[rsp+32800] # 64 * 8 value slots
    lea r9,[rsp+33312] # 64 * 8 local slots
next:
    lea rax,[rsi+10]
    cmp rax,r15
    ja invalid
    movzx ecx,byte ptr [rsi]
    cmp byte ptr [rsi+1],1
    jne invalid
    mov rax,[rsi+2]
    add rsi,10
    cmp ecx,1
    je push_value
    cmp ecx,5
    je load_local
    cmp ecx,4
    je bind_local
    test rax,rax
    jnz invalid          # reserved operand must be zero
    test ecx,ecx
    jz return_value
    cmp ecx,2
    je binary
    cmp ecx,3
    je binary
    cmp ecx,6
    jb invalid
    cmp ecx,8
    ja invalid
binary:
    cmp ebx,2
    jb invalid
    dec ebx
    mov rax,[r8+rbx*8]
    cmp ecx,2
    je plus
    cmp ecx,3
    je minus
    cmp ecx,6
    je modulo
    cmp rax,63
    ja invalid
    cmp ecx,7
    je left_shift
    mov ecx,eax
    shr qword ptr [r8+rbx*8-8],cl
    jmp next
left_shift:
    mov ecx,eax
    shl qword ptr [r8+rbx*8-8],cl
    jmp next
modulo:
    test rax,rax
    jz invalid
    mov r10,rax
    mov rax,[r8+rbx*8-8]
    xor edx,edx
    div r10
    mov [r8+rbx*8-8],rdx
    jmp next
minus:
    neg rax
plus:
    add [r8+rbx*8-8],rax
    jmp next
load_local:
    cmp rax,rbp
    jae invalid
    mov rax,[r9+rax*8]
push_value:
    cmp ebx,64
    jae limit
    mov [r8+rbx*8],rax
    inc ebx
    jmp next
bind_local:
    cmp rax,rbp
    jne invalid
    cmp ebp,64
    jae limit
    cmp ebx,1
    jne invalid
    mov rax,[r8]
    mov [r9+rbp*8],rax
    inc ebp
    xor ebx,ebx
    jmp next
return_value:
    cmp rsi,r15
    jne invalid
    cmp ebx,1
    jne invalid
    # Closed pure IR: result is constant, no runtime variable or stack slots.
    lea rsi,[rsp+33824]
    mov byte ptr [rsi],r14b
    mov qword ptr [rsi+1],0
    mov byte ptr [rsi+9],1
    mov rax,[r8]
    mov [rsi+10],rax
    mov byte ptr [rsi+18],0
    lea rbx,[rsi+19]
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
end:
