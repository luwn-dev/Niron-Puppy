/* NiCE-Adaptive A0: checked finite input, exact size/cost selection and encoding. */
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
/* header: n,budget,policy,allowed mask,cost[5] (all u64). */
.equ INPUT,72
.equ OUTPUT,43776
.equ FRAME,90256
.equ SIZES,90208
entry:
    sub rsp,FRAME
    mov rbx,rsp
    mov rsi,rbx
    mov edx,72
    call read_exact
    mov r12,[rbx]
    cmp r12,21845
    ja limit
    cmp qword ptr [rbx+16],1
    ja invalid
    mov rax,[rbx+24]
    test rax,rax
    jz invalid
    cmp rax,31
    ja invalid
    lea rsi,[rbx+INPUT]
    lea rdx,[r12*2]
    test rdx,rdx
    jz eof
    call read_exact
eof:
    lea rsi,[rbx+SIZES]
    mov edx,1
    xor eax,eax
    xor edi,edi
    syscall
    cmp eax,-4
    je eof
    test eax,eax
    js io_error
    jnz invalid
    xor r13d,r13d
    lea rsi,[rbx+INPUT]
    mov rcx,r12
    jrcxz counted
scan:
    movzx eax,byte ptr [rsi+1]
    cmp eax,20
    ja invalid
    cmp eax,1
    sbb r13,-1
    add rsi,2
    dec rcx
    jnz scan
counted:
    /* exact framed size (9 B mode + count) of each candidate */
    lea rax,[r12+9]
    mov [rbx+SIZES],rax
    lea rax,[r12*2+9]
    mov [rbx+SIZES+8],rax
    lea rax,[r12+r12*8]
    lea rdx,[r13+r13*4]
    lea rax,[rax+rdx+7]
    shr rax,3
    add rax,9
    mov [rbx+SIZES+16],rax
    lea rax,[r12+7]
    shr rax,3
    lea rax,[rax+r12+9]
    add rax,r13
    mov [rbx+SIZES+24],rax
    lea rax,[r12+4]
    xor edx,edx
    mov ecx,5
    div rcx
    lea rax,[rax*8+9]
    mov [rbx+SIZES+32],rax
    /* No unknown timing assumption: caller supplies total cost estimates. */
    mov r14d,5
    xor ecx,ecx
choose:
    bt [rbx+24],rcx
    jnc next_mode
    test ecx,ecx
    jnz available
    test r13,r13
    jnz next_mode
available:
    mov rax,[rbx+SIZES+rcx*8]
    cmp rax,[rbx+8]
    ja next_mode
    mov rdx,[rbx+32+rcx*8]
    cmp qword ptr [rbx+16],0
    je ordered
    xchg rax,rdx
ordered:
    cmp r14d,5
    je take
    cmp rax,r8
    jb take
    ja next_mode
    cmp rdx,r9
    jae next_mode
take:
    mov r14d,ecx
    mov r8,rax
    mov r9,rdx
next_mode:
    inc ecx
    cmp ecx,5
    jb choose
    cmp r14d,5
    je limit
    lea rsi,[rbx+OUTPUT]
    mov [rsi],r14b
    mov [rsi+1],r12
    add rsi,9
    lea rdi,[rbx+INPUT]
    mov rdx,r12
    test r14d,r14d
    jz raw_encode
    cmp r14d,1
    je dense_encode
    cmp r14d,2
    je prefix_call
    cmp r14d,3
    je mask_call
    call block_encode
    jmp encoded
prefix_call:
    call prefix_encode
    jmp encoded
mask_call:
    call mask_encode
    jmp encoded
raw_encode:
    mov rax,rdx
    test rdx,rdx
    jz encoded
raw_loop:
    mov cl,[rdi]
    mov [rsi],cl
    add rdi,2
    inc rsi
    dec rdx
    jnz raw_loop
    jmp encoded
dense_encode:
    lea rax,[rdx*2]
    mov rcx,rdx
    xchg rsi,rdi
    cld
    rep movsw
encoded:
    lea rdx,[rax+9]
    cmp rdx,[rbx+SIZES+r14*8]
    jne invalid
    lea rsi,[rbx+OUTPUT]
write_more:
    mov edi,1
    mov eax,edi
    syscall
    cmp eax,-4
    je write_more
    test eax,eax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jnz write_more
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
/* Existing trusted NiCE encoders, only reached after validation. */
prefix_encode:
    xor r8d,r8d
    xor r9d,r9d
    mov rax,rsi
    test rdx,rdx
    jz pe_done
pe_next:
    movzx r10d,word ptr [rdi]
    add rdi,2
    mov r11d,r10d
    and r10d,255
    shr r11d,8
    shl r10d,1
    mov ecx,9
    test r11d,r11d
    jz pe_add
    shl r10d,5
    lea r10d,[r10d+r11d*2+1]
    mov ecx,14
pe_add:
    xchg ecx,r9d
    shl r10d,cl
    or r8d,r10d
    add r9d,ecx
pe_flush:
    mov [rsi],r8b
    inc rsi
    shr r8d,8
    sub r9d,8
    cmp r9d,8
    jae pe_flush
    dec rdx
    jnz pe_next
    test r9d,r9d
    jz pe_done
    mov [rsi],r8b
    inc rsi
pe_done:
    sub rsi,rax
    mov rax,rsi
    ret
mask_encode:
    push rbx
    mov rax,rsi
    test rdx,rdx
    jz me_done
me_block:
    mov r8,rsi
    inc rsi
    mov r9d,8
    cmp rdx,r9
    cmovb r9,rdx
    lea r10,[rsi+r9]
    sub rdx,r9
    xor r11d,r11d
    mov ebx,1
me_next:
    movzx ecx,word ptr [rdi]
    mov [rsi],cl
    test ch,ch
    jz me_raw
    or r11d,ebx
    shr ecx,8
    mov [r10],cl
    inc r10
me_raw:
    shl ebx,1
    inc rsi
    add rdi,2
    dec r9d
    jnz me_next
    mov [r8],r11b
    mov rsi,r10
    test rdx,rdx
    jnz me_block
me_done:
    sub rsi,rax
    mov rax,rsi
    pop rbx
    ret
block_encode:
    mov rax,rsi
    test rdx,rdx
    jz be_done
be_block:
    mov qword ptr [rsi],0
    mov r8d,5
    cmp rdx,r8
    cmovb r8,rdx
    sub rdx,r8
    xor r9d,r9d
    xor r10d,r10d
be_next:
    movzx ecx,word ptr [rdi]
    mov [rsi+r10],cl
    shr ecx,8
    imul r9d,r9d,21
    add r9d,ecx
    add rdi,2
    inc r10d
    dec r8d
    jnz be_next
    mov [rsi+5],r9w
    shr r9d,16
    mov [rsi+7],r9b
    add rsi,8
    test rdx,rdx
    jnz be_block
be_done:
    sub rsi,rax
    mov rax,rsi
    ret
end:
