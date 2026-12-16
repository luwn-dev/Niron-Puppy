/* Native NAS3 memory operand lowering. Flat ELF64; external assembler for audit only. */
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
    sub rsp,131104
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
    cmp rax,-4
    je read_more
    test rax,rax
    js io_error
    jz parse
    add r12,rax
    jmp read_more
parse:
    mov r13,r12
    mov r12,rbx
    lea r14,[rbx+65552]
next:
    cmp r12,r13
    je output
    movzx eax,byte ptr [r12]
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
    cmp r9,7
    jb passthrough
    mov eax,[r8]
    cmp eax,0x2e343678
    je xop
    cmp eax,0x2e343661
    jne passthrough
    mov r15d,1
    cmp r9,10
    jb op
    mov rax,[r8+2]
    mov rdx,0x3a64646170732e34 # 4.spadd:
    cmp rax,rdx
    je sp_add
    mov rdx,0x3a62757370732e34 # 4.spsub:
    cmp rax,rdx
    je sp_sub
    jmp op
sp_add:
    mov r10d,0x910003ff
    jmp sp_adjust
sp_sub:
    mov r10d,0xd10003ff
sp_adjust:
    add r8,10
    mov ecx,3
    call hexnum
    test eax,15
    jnz invalid
    shl eax,10
    or eax,r10d
    jmp arm_emit
xop:
    xor r15d,r15d
op:
    mov eax,[r8+3]
    cmp eax,0x3a646c2e
    je load
    cmp eax,0x3a74732e
    jne passthrough
    mov r10d,0x89
    jmp operands
load:
    mov r10d,0x8b
operands:
    add r8,7
    call reg
    mov r11d,eax
    call comma
    test r15d,r15d
    jz base_reg
    mov rdx,r12
    sub rdx,r8
    cmp rdx,2
    jb invalid
    cmp word ptr [r8],0x7073
    jne base_reg
    add r8,2
    mov eax,31
    jmp base_done
base_reg:
    call reg
base_done:
    mov r9d,eax
    call comma
    test r15d,r15d
    jnz arm
    mov ecx,8
    call hexnum
    push rax
    mov eax,r9d
    shr eax,3
    mov edx,r11d
    shr edx,3
    shl edx,2
    or eax,edx
    or eax,0x48
    shl r10d,8
    or eax,r10d
    mov edx,r11d
    and edx,7
    shl edx,3
    or edx,0x80
    and r9d,7
    or edx,r9d
    shl edx,16
    or eax,edx
    mov ecx,3
    cmp r9d,4
    jne xemit
    or eax,0x24000000
    inc ecx
xemit:
    call emit_bytes
    pop rax
    mov ecx,4
    call emit_bytes
    jmp next
arm:
    mov ecx,4
    call hexnum
    movsx eax,ax
    test eax,eax
    js arm_unscaled
    test eax,7
    jnz arm_unscaled
    cmp eax,32760
    ja invalid
    shr eax,3
    shl eax,10
    shl r9d,5
    or eax,r9d
    or eax,r11d
    cmp r10d,0x8b
    jne arm_store
    or eax,0xf9400000
    jmp arm_emit
arm_store:
    or eax,0xf9000000
    jmp arm_emit
arm_unscaled:
    cmp eax,-256
    jl invalid
    cmp eax,255
    jg invalid
    and eax,0x1ff
    shl eax,12
    shl r9d,5
    or eax,r9d
    or eax,r11d
    cmp r10d,0x8b
    jne arm_unscaled_store
    or eax,0xf8400000
    jmp arm_emit
arm_unscaled_store:
    or eax,0xf8000000
arm_emit:
    mov ecx,4
    call emit_bytes
    jmp next
reg:
    mov edi,114
    mov esi,15
    test r15d,r15d
    jz reg_parse
    mov edi,120
    mov esi,30
reg_parse:
    cmp r8,r12
    jae invalid
    movzx eax,byte ptr [r8]
    cmp eax,edi
    jne invalid
    inc r8
    cmp r8,r12
    jae invalid
    movzx eax,byte ptr [r8]
    sub eax,48
    cmp eax,9
    ja invalid
    inc r8
    cmp r8,r12
    je reg_done
    movzx edx,byte ptr [r8]
    sub edx,48
    cmp edx,9
    ja reg_done
    test eax,eax
    jz invalid
    imul eax,eax,10
    add eax,edx
    inc r8
reg_done:
    cmp eax,esi
    ja invalid
    ret
comma:
    cmp r8,r12
    jae invalid
    cmp byte ptr [r8],44
    jne invalid
    inc r8
    ret
hexnum:
    mov rdx,r12
    sub rdx,r8
    cmp rdx,rcx
    jne invalid
    xor eax,eax
hexloop:
    movzx edx,byte ptr [r8]
    inc r8
    sub edx,48
    cmp edx,9
    jbe hex_digit
    movzx edx,byte ptr [r8-1]
    or edx,32
    sub edx,97
    cmp edx,5
    ja invalid
    add edx,10
hex_digit:
    shl eax,4
    or eax,edx
    dec ecx
    jnz hexloop
    ret
emit_bytes:
    lea rdx,[rcx+rcx*2]
    add rdx,r14
    lea rdi,[rbx+131088]
    cmp rdx,rdi
    ja limit
    lea rsi,[rip+digits]
emit_loop:
    mov edx,eax
    and edx,255
    shr edx,4
    mov dl,[rsi+rdx]
    mov [r14],dl
    mov edx,eax
    and edx,15
    mov dl,[rsi+rdx]
    mov [r14+1],dl
    mov byte ptr [r14+2],32
    add r14,3
    shr eax,8
    dec ecx
    jnz emit_loop
    ret
passthrough:
    lea rdx,[r14+r9+1]
    lea rdi,[rbx+131088]
    cmp rdx,rdi
    ja limit
    mov rcx,r9
    mov rsi,r8
    mov rdi,r14
    rep movsb
    mov byte ptr [rdi],32
    lea r14,[rdi+1]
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
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_more
    test rax,rax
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
    mov eax,60
    syscall
digits: .ascii "0123456789abcdef"
end:
