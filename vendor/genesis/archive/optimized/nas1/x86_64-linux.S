/* Native NAS1 -> NAS0 lowering, flat ELF64. External as for audit only. */
.intel_syntax noprefix
.text
image:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x400000+entry-image,ph-image,0
.long 0
.short 64,56,1,0,0,0
ph:
.long 1,5
.quad 0,0x400000,0x400000,end-image,end-image,4096
entry:
    sub rsp,139280
    cld
    mov rbx,rsp
    mov r12,rbx
read_more:
    lea rdx,[rbx+65537]
    sub rdx,r12
    jz limit
    xor eax,eax
    xor edi,edi
    mov rsi,r12
    syscall
    cmp eax,-4
    je read_more
    test eax,eax
    js io_error
    jz parse
    add r12,rax
    jmp read_more
parse:
    mov r13,r12
    mov r12,rbx
    lea r14,[rbx+65552]
    xor r15d,r15d
next:
    cmp r12,r13
    je output
    mov al,[r12]
    inc r12
    cmp al,35
    je comment
    cmp al,32
    je next
    cmp al,9
    jb invalid
    cmp al,13
    jbe next
    lea r8,[r12-1]
scan:
    cmp r12,r13
    je token
    mov al,[r12]
    cmp al,35
    je token
    cmp al,32
    je token
    cmp al,9
    jb scan_more
    cmp al,13
    jbe token
scan_more:
    inc r12
    jmp scan
token:
    mov r9,r12
    sub r9,r8
    lea r10,[rip+table]
match:
    movzx eax,byte ptr [r10]
    test eax,eax
    jz raw
    cmp r9,rax
    jb advance
    cmp byte ptr [r10+2],0
    jne prefix
    cmp r9,rax
    jne advance
    jmp compare
prefix:
    cmp r9,rax
    je advance
compare:
    mov ecx,eax
    mov rsi,r8
    lea rdi,[r10+3]
    repe cmpsb
    jne advance
    movzx r11d,byte ptr [r10+2]
    movzx ecx,byte ptr [r10+1]
    lea rsi,[r10+rax+3]
    lea rdx,[r14+rcx]
    lea rdi,[rbx+131088]
    cmp rdx,rdi
    ja limit
    mov rdi,r14
    rep movsb
    mov r14,rdi
    test r11d,r11d
    jz next
    add r8,rax
    sub r9,rax
    jmp name
advance:
    movzx ecx,byte ptr [r10+1]
    lea r10,[r10+rax+3]
    add r10,rcx
    jmp match
raw:
    cmp r9,2
    jne invalid
    movzx eax,byte ptr [r8]
    call hexcheck
    movzx eax,byte ptr [r8+1]
    call hexcheck
    lea rdx,[r14+3]
    lea rdi,[rbx+131088]
    cmp rdx,rdi
    ja limit
    mov ax,[r8]
    mov [r14],ax
    mov byte ptr [r14+2],32
    mov r14,rdx
    jmp next
hexcheck:
    cmp al,48
    jb invalid
    cmp al,57
    jbe hexok
    or al,32
    cmp al,97
    jb invalid
    cmp al,102
    ja invalid
hexok:
    ret
name:
    cmp r9,31
    ja invalid
    xor ecx,ecx
validate:
    mov al,[r8+rcx]
    cmp al,95
    je valid_char
    cmp ecx,0
    je letter
    cmp al,48
    jb letter
    cmp al,57
    jbe valid_char
letter:
    or al,32
    cmp al,97
    jb invalid
    cmp al,122
    ja invalid
valid_char:
    inc ecx
    cmp rcx,r9
    jb validate
    xor r10d,r10d
lookup:
    cmp r10d,r15d
    je new_name
    mov eax,r10d
    shl eax,5
    lea rdi,[rbx+rax+131088]
    cmp [rdi],r9b
    jne lookup_next
    inc rdi
    mov rsi,r8
    mov rcx,r9
    repe cmpsb
    je emit_name
lookup_next:
    inc r10d
    jmp lookup
new_name:
    cmp r15d,256
    jae limit
    mov eax,r15d
    shl eax,5
    lea rdi,[rbx+rax+131088]
    mov [rdi],r9b
    inc rdi
    mov rcx,r9
    mov rsi,r8
    rep movsb
    inc r15d
emit_name:
    lea rdx,[r14+4]
    lea rdi,[rbx+131088]
    cmp rdx,rdi
    ja limit
    mov [r14],r11b
    mov eax,r10d
    shr eax,4
    lea rsi,[rip+digits]
    mov al,[rsi+rax]
    mov [r14+1],al
    and r10d,15
    mov al,[rsi+r10]
    mov [r14+2],al
    mov byte ptr [r14+3],32
    mov r14,rdx
    jmp next
comment:
    cmp r12,r13
    je output
    cmp byte ptr [r12],10
    lea r12,[r12+1]
    jne comment
    jmp next
output:
    lea rsi,[rbx+65552]
    mov rdx,r14
    sub rdx,rsi
write_more:
    test rdx,rdx
    jz success
    mov edi,1
    mov eax,edi
    syscall
    cmp eax,-4
    je write_more
    test eax,eax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jmp write_more
success:
    xor edi,edi
    jmp finish
io_error:
    mov edi,1
    jmp finish
invalid:
    mov edi,2
    jmp finish
limit:
    mov edi,3
finish:
    xor eax,eax
    mov al,60
    syscall
.macro item key, expansion, marker=0
    .byte 1f-0f,3f-2f,\marker
0:  .ascii "\key"
1:
2:  .ascii "\expansion"
3:
.endm
table:
    item "ret", "c3 "
    item "nop", "90 "
    item "syscall", "0f 05 "
    item "ud2", "0f 0b "
    item "int3", "cc "
    item "jmp:", "e9 ", 37
    item "call:", "e8 ", 37
    item "je:", "0f 84 ", 37
    item "jne:", "0f 85 ", 37
    item "jmp8:", "eb ", 33
    item "je8:", "74 ", 33
    item "jne8:", "75 ", 33
    item "a64.ret", "c0 03 5f d6 "
    item "a64.nop", "1f 20 03 d5 "
    item "a64.svc0", "01 00 00 d4 "
    item "a64.b:", "", 94
    item "a64.bl:", "", 126
    item "a64.b.eq:", "", 71
    item "a64.b.ne:", "", 72
    item "a64.b.hs:", "", 73
    item "a64.b.lo:", "", 74
    item "a64.b.mi:", "", 75
    item "a64.b.pl:", "", 76
    item "a64.b.vs:", "", 77
    item "a64.b.vc:", "", 78
    item "a64.b.hi:", "", 79
    item "a64.b.ls:", "", 80
    item "a64.b.ge:", "", 81
    item "a64.b.lt:", "", 82
    item "a64.b.gt:", "", 83
    item "a64.b.le:", "", 84
    item "jb:", "0f 82 ", 37
    item "jae:", "0f 83 ", 37
    item "jbe:", "0f 86 ", 37
    item "ja:", "0f 87 ", 37
    item "jl:", "0f 8c ", 37
    item "jge:", "0f 8d ", 37
    item "jle:", "0f 8e ", 37
    item "jg:", "0f 8f ", 37
    item ":", "", 64
    item "%", "", 37
    item "!", "", 33
    item "&", "", 38
    .byte 0
digits: .ascii "0123456789abcdef"
end:
