/* Genesis G1a: flat ELF64 numeric-label assembler. */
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
    sub rsp,132112
    mov r13,rsp                 # input: 65537 bytes
    lea r14,[r13+65552]         # output: 65536 bytes
    lea r15,[r14+65536]         # labels: 256 dwords
    mov rdi,r15
    mov eax,-1
    mov ecx,256
    cld
    rep stosd
    mov r12,r13
read_more:
    lea rdx,[r13+65537]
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
    jz parse_start
    add r12,rax
    jmp read_more
parse_start:
    xor r10d,r10d
pass_start:
    mov rbx,r13
    xor r9d,r9d
next:
    cmp rbx,r12
    je pass_end
    mov al,[rbx]
    inc rbx
    cmp al,35
    je comment
    cmp al,32
    je next
    cmp al,9
    jb invalid
    cmp al,13
    jbe next
    cmp al,64
    je define
    cmp al,37
    je rel32
    cmp al,33
    je rel8
    cmp al,38
    je abs32
    cmp al,94
    je arm_b
    cmp al,126
    je arm_bl
    cmp al,71
    jb raw_byte
    cmp al,84
    jbe arm_cond
raw_byte:
    dec rbx
    call pair
    cmp r9d,65536
    jae limit
    mov [r14+r9],al
    inc r9d
    jmp next
comment:
    cmp rbx,r12
    je pass_end
    cmp byte ptr [rbx],10
    lea rbx,[rbx+1]
    jne comment
    jmp next
define:
    call pair
    test r10d,r10d
    jnz next
    cmp dword ptr [r15+rax*4],-1
    jne invalid
    mov [r15+rax*4],r9d
    jmp next
rel32:
    mov r8d,4
    jmp reference
rel8:
    mov r8d,1
    jmp reference
abs32:
    mov r8d,4
    jmp absolute
arm_cond:
    movzx r11d,al
    sub r11d,71
    or r11d,0x54000000
    jmp arm_branch
arm_b:
    mov r11d,0x14000000
    jmp arm_branch
arm_bl:
    mov r11d,0x94000000
arm_branch:
    mov r8d,4
    test r9b,3
    jnz invalid
    call pair
    test r10d,r10d
    jz placeholder
    mov eax,[r15+rax*4]
    cmp eax,-1
    je invalid
    test al,3
    jnz invalid
    sub eax,r9d
    # The 64 KiB output bound is within signed imm26 range.
    sar eax,2
    cmp r11d,0x54000000
    jb arm_imm26
    cmp r11d,0x5400000d
    ja arm_imm26
    # 64 KiB image bound also fits signed imm19.
    and eax,0x7ffff
    shl eax,5
    jmp arm_combine
arm_imm26:
    and eax,0x03ffffff
arm_combine:
    or eax,r11d
    jmp emit_reference
reference:
    call pair
    test r10d,r10d
    jz placeholder
    mov eax,[r15+rax*4]
    cmp eax,-1
    je invalid
    sub eax,r9d
    sub eax,r8d
    cmp r8d,1
    jne emit_reference
    cmp eax,-128
    jl invalid
    cmp eax,127
    jg invalid
    jmp emit_reference
absolute:
    call pair
    test r10d,r10d
    jz placeholder
    mov eax,[r15+rax*4]
    cmp eax,-1
    je invalid
    jmp emit_reference
placeholder:
    xor eax,eax
emit_reference:
    lea edx,[r9+r8]
    cmp edx,65536
    ja limit
    cmp r8d,1
    je emit_one
    mov [r14+r9],eax
    jmp advance
emit_one:
    mov [r14+r9],al
advance:
    mov r9d,edx
    jmp next
pass_end:
    test r10d,r10d
    jnz output
    inc r10d
    jmp pass_start
output:
    mov rsi,r14
    mov edx,r9d
write_more:
    test edx,edx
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
pair:
    lea rdx,[rbx+2]
    cmp rdx,r12
    ja invalid
    movzx eax,byte ptr [rbx]
    call nibble
    mov ecx,eax
    movzx eax,byte ptr [rbx+1]
    call nibble
    shl ecx,4
    or eax,ecx
    add rbx,2
    ret
nibble:
    cmp eax,48
    jb invalid
    cmp eax,57
    ja letter
    sub eax,48
    ret
letter:
    or eax,32
    sub eax,97
    cmp eax,5
    ja invalid
    add eax,10
    ret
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
end:
