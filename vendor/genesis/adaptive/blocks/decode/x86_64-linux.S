/* NiCE-Adaptive A1: strict canonical frame decoder. */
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
.equ OUTPUT,46448
.equ FRAME,90144
entry:
    sub rsp,FRAME
    mov rbx,rsp
    mov r12,rbx
read_more:
    lea rdx,[rbx+46431]
    sub rdx,r12
    jz limit
    mov rsi,r12
    xor eax,eax
    xor edi,edi
    syscall
    cmp eax,-4
    je read_more
    test eax,eax
    js io_error
    jz parse
    add r12,rax
    jmp read_more
parse:
    lea rsi,[rbx+9]
    cmp r12,rsi
    jb invalid
    movzx eax,byte ptr [rbx]
    cmp eax,5
    ja invalid
    mov r13,[rbx+1]
    cmp r13,21845
    ja limit
    lea r14,[rbx+OUTPUT]
    /* Safe prefix lookahead into explicit initialized guard bytes. */
    mov dword ptr [r12],0
    xor ebp,ebp
    cmp eax,5
    jne dispatch_mode
    test r13,r13
    jz invalid
    mov rbp,r13
    jmp next_chunk
dispatch_mode:
    test r13,r13
    jz chunk_done
    test eax,eax
    jz raw_loop
    cmp eax,1
    je dense_loop
    cmp eax,2
    je prefix_start
    cmp eax,3
    je mask_block
    jmp block_group
raw_loop:
    cmp rsi,r12
    jae invalid
    movzx eax,byte ptr [rsi]
    inc rsi
    mov [r14],ax
    add r14,2
    dec r13
    jnz raw_loop
    jmp chunk_done
dense_loop:
    lea rax,[rsi+2]
    cmp rax,r12
    ja invalid
    movzx eax,word ptr [rsi]
    cmp ah,20
    ja invalid
    mov [r14],ax
    add r14,2
    add rsi,2
    dec r13
    jnz dense_loop
    jmp chunk_done
prefix_start:
    xor ecx,ecx
prefix_loop:
    cmp rsi,r12
    jae invalid
    mov r8d,[rsi]
    shr r8d,cl
    test r8b,1
    jnz prefix_tag
    shr r8d,1
    movzx r8d,r8b
    add ecx,9
    jmp prefix_advance
prefix_tag:
    mov r9d,r8d
    shr r9d,1
    and r9d,31
    jz invalid
    cmp r9d,20
    ja invalid
    shl r9d,8
    shr r8d,6
    movzx r8d,r8b
    or r8d,r9d
    add ecx,14
prefix_advance:
    mov eax,ecx
    shr eax,3
    add rsi,rax
    and ecx,7
    cmp rsi,r12
    ja invalid
    jb prefix_store
    test ecx,ecx
    jnz invalid
prefix_store:
    mov [r14],r8w
    add r14,2
    dec r13
    jnz prefix_loop
    test ecx,ecx
    jz chunk_done
    movzx eax,byte ptr [rsi]
    shr eax,cl
    jnz invalid
    inc rsi
    jmp chunk_done
mask_block:
    cmp rsi,r12
    jae invalid
    movzx r8d,byte ptr [rsi]
    inc rsi
    mov r9d,8
    cmp r13,r9
    cmovb r9,r13
    sub r13,r9
    lea r10,[rsi+r9]
    cmp r10,r12
    ja invalid
mask_loop:
    movzx eax,byte ptr [rsi]
    inc rsi
    shr r8d,1
    jnc mask_store
    cmp r10,r12
    jae invalid
    movzx edx,byte ptr [r10]
    inc r10
    test edx,edx
    jz invalid
    cmp edx,20
    ja invalid
    shl edx,8
    or eax,edx
mask_store:
    mov [r14],ax
    add r14,2
    dec r9d
    jnz mask_loop
    test r8d,r8d
    jnz invalid
    mov rsi,r10
    test r13,r13
    jnz mask_block
    jmp chunk_done
block_group:
    lea rax,[rsi+8]
    cmp rax,r12
    ja invalid
    mov r8d,5
    cmp r13,r8
    cmovb r8,r13
    sub r13,r8
    mov r9d,r8d
block_padding:
    cmp r9d,5
    je block_rank
    cmp byte ptr [rsi+r9],0
    jne invalid
    inc r9d
    jmp block_padding
block_rank:
    lea r10,[r14+r8*2]
    mov eax,[rsi+4]
    shr eax,8
    mov ecx,21
block_loop:
    xor edx,edx
    div ecx
    dec r8d
    shl edx,8
    mov dl,[rsi+r8]
    mov [r14+r8*2],dx
    test r8d,r8d
    jnz block_loop
    test eax,eax
    jnz invalid
    mov r14,r10
    add rsi,8
    test r13,r13
    jnz block_group
chunk_done:
    test rbp,rbp
    jz done
next_chunk:
    cmp rsi,r12
    jae invalid
    movzx eax,byte ptr [rsi]
    inc rsi
    cmp eax,4
    ja invalid
    mov r13d,256
    cmp rbp,r13
    cmovb r13,rbp
    sub rbp,r13
    jmp dispatch_mode
done:
    cmp rsi,r12
    jne invalid
    lea rsi,[rbx+OUTPUT]
    mov rdx,r14
    sub rdx,rsi
    jz success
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
success:
    xor edi,edi
    jmp finish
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
