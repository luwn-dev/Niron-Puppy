/* Native NAS2 operand lowering. Flat ELF64; external assembler for audit only. */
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
    cmp r9,8
    jb passthrough
    lea r10,[rip+ops]
find_op:
    movzx eax,byte ptr [r10]
    test eax,eax
    jz passthrough
    cmp r9,rax
    jb advance
    mov ecx,eax
    mov rsi,r8
    lea rdi,[r10+8]
    repe cmpsb
    jne advance
    movzx r15d,byte ptr [r10+1]
    mov edi,[r10+4]
    add r8,rax
    mov r10d,edi
    cmp r15d,3
    jae arm
    call xreg
    mov r11d,eax
    call comma
    cmp r15d,2
    je ximm
    call xreg
    cmp r8,r12
    jne invalid
    mov edx,eax
    shr edx,3
    shl edx,2
    mov ecx,r11d
    shr ecx,3
    or edx,ecx
    or edx,0x48
    and eax,7
    shl eax,3
    and r11d,7
    or eax,r11d
    or eax,0xc0
    shl eax,16
    shl r10d,8
    or eax,r10d
    or eax,edx
    mov ecx,3
    jmp emit
ximm:
    mov rdx,r12
    sub rdx,r8
    cmp rdx,16
    jne invalid
    mov edi,r11d
    shr edi,3
    or edi,0x48
    and r11d,7
    or r11d,0xb8
    shl r11d,8
    or edi,r11d
    push rdi
    mov ecx,16
    call hexnum
    pop rdi
    push rax
    mov eax,edi
    mov ecx,2
    call emit_bytes
    pop rax
    mov ecx,8
    jmp emit
arm:
    cmp r15d,6
    jae armcmp
    call areg
    or r10d,eax
    call comma
    cmp r15d,4
    je armimm
    call areg
    shl eax,5
    or r10d,eax
    call comma
    cmp r15d,5
    je armaddi
    call areg
    shl eax,16
    or r10d,eax
    cmp r8,r12
    jne invalid
    jmp armout
armcmp:
    call areg
    shl eax,5
    or r10d,eax
    call comma
    cmp r15d,7
    je armaddi
    call areg
    shl eax,16
    or r10d,eax
    cmp r8,r12
    jne invalid
    jmp armout
armimm:
    mov ecx,4
    call hexnum
    shl eax,5
    or r10d,eax
    jmp armout
armaddi:
    mov ecx,3
    call hexnum
    shl eax,10
    or r10d,eax
armout:
    mov eax,r10d
    mov ecx,4
    jmp emit
advance:
    lea r10,[r10+rax+8]
    jmp find_op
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
xreg:
    mov edi,114
    mov esi,15
    jmp reg
areg:
    mov edi,120
    mov esi,30
reg:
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
    shl rax,4
    or rax,rdx
    dec ecx
    jnz hexloop
    ret
emit:
    call emit_bytes
    jmp next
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
    shr rax,8
    dec ecx
    jnz emit_loop
    ret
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
.macro op key, kind, opcode
    .byte 1f-0f,\kind
    .short 0
    .long \opcode
0:  .ascii "\key"
1:
.endm
ops:
    op "x64.mov:",1,0x89
    op "x64.add:",1,0x01
    op "x64.sub:",1,0x29
    op "x64.xor:",1,0x31
    op "x64.and:",1,0x21
    op "x64.or:",1,0x09
    op "x64.cmp:",1,0x39
    op "x64.movi:",2,0
    op "a64.add:",3,0x8b000000
    op "a64.sub:",3,0xcb000000
    op "a64.xor:",3,0xca000000
    op "a64.and:",3,0x8a000000
    op "a64.or:",3,0xaa000000
    op "a64.movi:",4,0xd2800000
    op "a64.addi:",5,0x91000000
    op "a64.subi:",5,0xd1000000
    op "a64.cmp:",6,0xeb00001f
    op "a64.cmpi:",7,0xf100001f
    .byte 0
digits: .ascii "0123456789abcdef"
end:
