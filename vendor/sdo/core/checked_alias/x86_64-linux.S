/* V5: causally exclusive overlapping packed views and direct lowering. */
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
    sub rsp,7672
    mov rbx,rsp
    lea rsi,[rbx+3584]
    mov edx,24
    call read_exact
    mov rax,[rbx+3584]
    cmp rax,4096
    ja limit
    mov [rbx+3632],rax # arena budget
    mov r12,[rbx+3592] # domains
    mov r14,[rbx+3600] # events
    test r12,r12
    jz invalid
    test r14,r14
    jz invalid
    cmp r12,64
    ja limit
    cmp r14,64
    ja limit
    mov [rbx+3640],r12
    mov byte ptr [rbx+3648],0 # read seen
    xor r15d,r15d
regions:
    cmp r15,r12
    je init_events
    lea rsi,[rbx+3584]
    mov edx,24
    call read_exact
    mov r8,[rbx+3584] # offset
    mov r9,[rbx+3592] # N
    mov r10,[rbx+3600] # W
    test r9,r9
    jz invalid
    test r10,r10
    jz invalid
    cmp r10,64
    ja invalid
    mov rax,r9
    mul r10
    test rdx,rdx
    jnz limit
    mov rdx,rax
    shr rax,3
    and edx,7
    cmp edx,1
    sbb rax,-1
    add rax,r8
    jc limit
    cmp rax,[rbx+3632]
    ja limit
    mov rbp,rax # checked end
    imul rax,r15,48
    lea rdi,[rbx+512+rax]
    mov [rdi],r8
    mov [rdi+8],r9
    mov [rdi+16],r10
    xor eax,eax
    mov [rdi+24],rax # last event bit
    mov [rdi+32],rax # inactive
    mov [rdi+40],rbp # physical end
    inc r15
    jmp regions
init_events:
    lea rax,[rbx+3664]
    mov [rbx+7664],rax
    xor r15d,r15d
    mov ebp,1
next:
    cmp r15,r14
    je closed_regions
    lea rsi,[rbx+3584]
    mov edx,48
    call read_exact
    mov rax,[rbx+3584]
    lea rdx,[rbp-1]
    not rdx
    test rax,rdx
    jnz invalid
    xor r8d,r8d
closure:
    test rax,rax
    jz closed
    bsf rcx,rax
    or r8,[rbx+rcx*8]
    lea rdx,[rax-1]
    and rax,rdx
    jmp closure
closed:
    mov rax,r8
    or rax,rbp
    mov [rbx+r15*8],rax
    mov rdx,[rbx+3592] # opcode
    mov rcx,[rbx+3600] # domain, 1..R
    mov r9,[rbx+3608] # index domain
    mov r10,[rbx+3616] # index
    mov r11,[rbx+3624] # value
    test rdx,rdx
    jnz domain_op
    or rcx,r9
    or rcx,r10
    or rcx,r11
    jnz invalid
    jmp advance_event
domain_op:
    cmp rdx,4
    ja invalid
    test rcx,rcx
    jz invalid
    cmp rcx,[rbx+3640]
    ja invalid
    imul rax,rcx,48
    lea rdi,[rbx+464+rax]
    mov rax,[rdi+24]
    test rax,rax
    jz state
    test r8,rax
    jz invalid
state:
    mov [rdi+24],rbp
    cmp rdx,3
    jb access
    or r9,r10
    or r9,r11
    jnz invalid
    cmp rdx,3
    jne release
    cmp byte ptr [rdi+32],0
    jne invalid
    # All overlapping domains must be inactive and their last operation
    # (a release if previously acquired) must be a strict causal ancestor.
    lea rsi,[rbx+512]
    mov rcx,[rbx+3640]
check_alias:
    cmp rsi,rdi
    je next_alias
    mov rax,[rsi+40]
    cmp [rdi],rax
    jae next_alias
    mov rax,[rdi+40]
    cmp [rsi],rax
    jae next_alias
    cmp byte ptr [rsi+32],0
    jne invalid
    mov rax,[rsi+24]
    test rax,rax
    jz next_alias
    test r8,rax
    jz invalid
next_alias:
    add rsi,48
    dec rcx
    jnz check_alias
    mov byte ptr [rdi+32],1
    jmp advance_event
release:
    cmp byte ptr [rdi+32],1
    jne invalid
    mov byte ptr [rdi+32],0
    jmp advance_event
access:
    cmp byte ptr [rdi+32],1
    jne invalid
    cmp rcx,r9
    jne invalid
    cmp r10,[rdi+8]
    jae invalid
    mov r13,[rdi+16]
    cmp rdx,1
    jne check_value
    test r11,r11
    jnz invalid
    cmp byte ptr [rbx+3648],0
    jne invalid
    mov byte ptr [rbx+3648],1
    jmp emit_op
check_value:
    cmp r13,64
    je emit_op
    mov rax,r11
    mov ecx,r13d
    shr rax,cl
    test rax,rax
    jnz invalid
emit_op:
    mov r9,r10
    imul r9,r13
    mov rax,[rdi]
    shl rax,3
    add r9,rax
    mov rdi,[rbx+7664]
    mov r10,r13
    cmp rdx,1
    je emit_read
    mov r8,r11
write_bit:
    lea rax,[rdi+7]
    lea rcx,[rbx+7664]
    cmp rax,rcx
    ja limit
    mov rax,r9
    shr rax,3
    mov [rdi+2],eax
    mov ecx,r9d
    and ecx,7
    mov eax,1
    shl eax,cl
    test r8b,1
    jnz set_bit
    not eax
    mov word ptr [rdi],0xa680 # AND byte [rsi+disp32],imm8
    jmp write_imm
set_bit:
    mov word ptr [rdi],0x8e80 # OR byte [rsi+disp32],imm8
write_imm:
    mov [rdi+6],al
    add rdi,7
    shr r8,1
    inc r9
    dec r10
    jnz write_bit
    jmp save_cursor
emit_read:
    lea rax,[rdi+2]
    lea rcx,[rbx+7664]
    cmp rax,rcx
    ja limit
    mov word ptr [rdi],0xc031
    add rdi,2
    add r9,r13
read_bit:
    lea rax,[rdi+19]
    cmp rax,rcx
    ja limit
    dec r9
    mov rax,r9
    shr rax,3
    mov word ptr [rdi],0xb60f
    mov byte ptr [rdi+2],0x8e # MOVZX ECX,[RSI+disp32]
    mov [rdi+3],eax
    mov word ptr [rdi+7],0xe9c1 # SHR ECX,imm8
    mov eax,r9d
    and eax,7
    mov [rdi+9],al
    # 83 e1 01 48 d1 e0 48 09 c8
    mov dword ptr [rdi+10],0x4801e183
    mov dword ptr [rdi+14],0x0948e0d1
    mov byte ptr [rdi+18],0xc8
    add rdi,19
    dec r10
    jnz read_bit
save_cursor:
    mov [rbx+7664],rdi
advance_event:
    shl rbp,1
    inc r15
    jmp next
closed_regions:
    cmp byte ptr [rbx+3648],1
    jne invalid
    xor ecx,ecx
check_closed:
    cmp rcx,[rbx+3640]
    je finish_code
    imul rax,rcx,48
    cmp byte ptr [rbx+544+rax],0
    jne invalid
    inc rcx
    jmp check_closed
finish_code:
    mov rdi,[rbx+7664]
    lea rax,[rbx+7664]
    cmp rdi,rax
    jae limit
    mov byte ptr [rdi],0xc3
    inc rdi
    mov [rbx+7664],rdi
eof:
    lea rsi,[rbx+3584]
    mov edx,1
    xor eax,eax
    xor edi,edi
    syscall
    cmp eax,-4
    je eof
    test eax,eax
    js io_error
    jnz invalid
    lea rsi,[rbx+3664]
    mov rdx,[rbx+7664]
    sub rdx,rsi
write_all:
    mov edi,1
    mov eax,edi
    syscall
    cmp eax,-4
    je write_all
    test eax,eax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jnz write_all
    xor edi,edi
    jmp finish
read_exact:
    xor eax,eax
    xor edi,edi
    syscall
    cmp eax,-4
    je read_exact
    test eax,eax
    js io_error
    jz invalid
    add rsi,rax
    sub rdx,rax
    jnz read_exact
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
