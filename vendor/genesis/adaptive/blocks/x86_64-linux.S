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
/* A2: n,budget,mask (3 u64), then dense rank records. */
.equ INPUT,24
.equ OUTPUT,43728
.equ PLAN,90240
.equ FRAME,90432
entry:
    sub rsp,FRAME
    mov rbx,rsp
    mov rsi,rbx
    mov edx,24
    call read_exact
    mov r12,[rbx]
    cmp r12,21845
    ja limit
    mov rax,[rbx+16]
    dec rax
    cmp rax,30
    ja invalid
    lea rsi,[rbx+INPUT]
    lea rdx,[r12*2]
    test rdx,rdx
    jz eof
    call read_exact
eof:
    lea rsi,[rbx+PLAN]
    mov edx,1
    xor eax,eax
    xor edi,edi
    syscall
    cmp eax,-4
    je eof
    test eax,eax
    js io_error
    jnz invalid
    lea rdi,[rbx+INPUT]
    mov rdx,r12
    call count_tags
    call select_mode
    mov [rbx+PLAN+96],rax
    mov [rbx+PLAN+104],cl
    /* Fixed blocks, with one mode byte per block. */
    lea r15,[rbx+INPUT]
    mov r13,r12
    xor r14d,r14d
    xor ebp,ebp
plan_loop:
    test r13,r13
    jz planned
    mov edx,256
    cmp r13,rdx
    cmovb rdx,r13
    mov rdi,r15
    call count_tags
    call select_mode
    cmp ecx,5
    je no_blocks
    mov [rbx+PLAN+rbp],cl
    lea r14,[r14+rax+1]
    inc ebp
    lea r15,[r15+rdx*2]
    sub r13,rdx
    jmp plan_loop
no_blocks:
    mov r14,-1
planned:
    /* Global wins ties; empty stream always uses global. */
    mov rax,[rbx+PLAN+96]
    movzx ecx,byte ptr [rbx+PLAN+104]
    test r12,r12
    jz global
    cmp r14,rax
    jae global
    mov rax,r14
    mov ecx,5
global:
    cmp rax,-1
    je limit
    add rax,9
    cmp rax,[rbx+8]
    ja limit
    mov [rbx+PLAN+112],rax
    lea rsi,[rbx+OUTPUT]
    mov [rsi],cl
    mov [rsi+1],r12
    add rsi,9
    lea rdi,[rbx+INPUT]
    mov rdx,r12
    cmp ecx,5
    je encode_blocks
    call encode_mode
    add rax,9
    jmp encoded
encode_blocks:
    mov r15,rdi
    mov r13,r12
    mov r14,rsi
    xor ebp,ebp
encode_loop:
    test r13,r13
    jz blocks_done
    movzx ecx,byte ptr [rbx+PLAN+rbp]
    mov [r14],cl
    inc r14
    mov edx,256
    cmp r13,rdx
    cmovb rdx,r13
    sub r13,rdx
    mov rdi,r15
    lea r15,[r15+rdx*2]
    mov rsi,r14
    call encode_mode
    add r14,rax
    inc ebp
    jmp encode_loop
blocks_done:
    lea rax,[rbx+OUTPUT]
    sub r14,rax
    mov rax,r14
encoded:
    cmp rax,[rbx+PLAN+112]
    jne invalid
    mov rdx,rax
    lea rsi,[rbx+OUTPUT]
    jmp write_more
/* rdi=records, rdx=count; returns r10=nonzero count, preserves rdx. */
count_tags:
    xor r10d,r10d
    mov rcx,rdx
    mov rsi,rdi
    jrcxz ct_done
ct_loop:
    movzx eax,byte ptr [rsi+1]
    cmp eax,20
    ja invalid
    cmp eax,1
    sbb r10,-1
    add rsi,2
    dec rcx
    jnz ct_loop
ct_done:
    ret
/* rdx=n, r10=s. Result rax=size, ecx=mode or 5/no candidate. */
select_mode:
    mov r8,-1
    mov r9d,5
    xor ecx,ecx
sm_loop:
    bt [rbx+16],rcx
    jnc sm_next
    mov rax,rdx
    test ecx,ecx
    jnz sm_dense
    test r10,r10
    jnz sm_next
    jmp sm_take
sm_dense:
    cmp ecx,1
    jne sm_prefix
    add rax,rax
    jmp sm_take
sm_prefix:
    cmp ecx,2
    jne sm_mask
    lea rax,[rdx+rdx*8]
    lea r11,[r10+r10*4]
    lea rax,[rax+r11+7]
    shr rax,3
    jmp sm_take
sm_mask:
    cmp ecx,3
    jne sm_block
    lea rax,[rdx+7]
    shr rax,3
    add rax,rdx
    add rax,r10
    jmp sm_take
sm_block:
    /* ceil(n/5), bounded n<=21845. Preserve input count. */
    push rdx
    lea eax,[edx+4]
    xor edx,edx
    mov r11d,5
    div r11d
    pop rdx
    shl eax,3
sm_take:
    cmp rax,r8
    jae sm_next
    mov r8,rax
    mov r9d,ecx
sm_next:
    inc ecx
    cmp ecx,5
    jb sm_loop
    mov rax,r8
    mov ecx,r9d
    ret
encode_mode:
    test ecx,ecx
    jz raw_encode
    cmp ecx,1
    je dense_encode
    cmp ecx,2
    je prefix_encode
    cmp ecx,3
    je mask_encode
    jmp block_encode
raw_encode:
    mov rax,rdx
    test rdx,rdx
    jz raw_done
raw_loop:
    mov cl,[rdi]
    mov [rsi],cl
    add rdi,2
    inc rsi
    dec rdx
    jnz raw_loop
raw_done:
    ret
dense_encode:
    lea rax,[rdx*2]
    mov rcx,rdx
    xchg rsi,rdi
    cld
    rep movsw
    ret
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
