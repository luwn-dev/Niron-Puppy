/* D1: three cached operand slots, bounded spill, direct native binary emission. */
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
    sub rsp,65536
    cld
    mov rbx,rsp
    lea r12,[rbx+16]
    lea r13,[r12+65500]
    xor r14d,r14d
    mov edx,9
    call read_exact
    movzx r15d,byte ptr [rbx]
    mov rbp,[rbx+1]
    shr rbp,3
    cmp r15b,'x'
    je next
    cmp r15b,'a'
    jne invalid
    shr rbp,1
next:
    mov edx,1
    call read_exact
    movzx eax,byte ptr [rbx]
    test eax,eax
    jz finish_ir
    cmp eax,1
    je constant
    cmp eax,6
    ja invalid
    cmp r14,2
    jb invalid
    sub eax,2
    mov [rbx+8],eax
    /* Register indices 0,1,2 cached; scratch 8,9 on x64; 3,4 on ARM. */
    cmp r14,3
    ja spilled_rhs
    lea rdi,[r14-2]
    lea rsi,[r14-1]
    jmp binary
spilled_rhs:
    mov esi,8
    cmp r15b,'a'
    jne rhs_pop
    mov esi,3
rhs_pop:
    mov edi,esi
    call pop_slot
    mov edi,2
    cmp r14,4
    je binary
    mov edi,9
    cmp r15b,'a'
    jne lhs_pop
    mov edi,4
lhs_pop:
    call pop_slot
binary:
    /* preserve destination and depth in helpers */
    cmp r15b,'a'
    je arm_bin
    mov eax,esi
    shr eax,3
    shl eax,2
    mov edx,edi
    shr edx,3
    or eax,edx
    or eax,0x48
    mov edx,[rbx+8]
    lea r8,[rip+xops]
    movzx edx,byte ptr [r8+rdx]
    shl edx,8
    or eax,edx
    mov edx,esi
    and edx,7
    shl edx,3
    mov ecx,edi
    and ecx,7
    or edx,ecx
    or edx,0xc0
    shl edx,16
    or eax,edx
    mov ecx,3
    call emit
    jmp bin_done
arm_bin:
    mov eax,[rbx+8]
    lea r8,[rip+aops]
    mov eax,[r8+rax*4]
    mov edx,esi
    shl edx,16
    or eax,edx
    mov edx,edi
    shl edx,5
    or eax,edx
    or eax,edi
    mov ecx,4
    call emit
bin_done:
    cmp r14,4
    jbe no_push
    call push_slot
no_push:
    dec r14
    jmp next
constant:
    inc r14
    /* budget only actual spills; 3 cached slots cost zero stack bytes */
    mov rax,r14
    sub rax,3
    jbe const_read
    cmp rax,rbp
    ja limit
const_read:
    mov edx,8
    call read_exact
    mov rax,[rbx]
    lea rdi,[r14-1]
    cmp r14,3
    jbe const_reg
    mov edi,8
    cmp r15b,'a'
    jne const_reg
    mov edi,3
const_reg:
    cmp r15b,'a'
    je arm_const
    /* MOVABS is used only when upper 32 bits are nonzero. */
    mov rdx,rax
    shr rdx,32
    jnz x_wide
    mov rdx,rax
    mov eax,edi
    and eax,7
    or eax,0xb8
    mov ecx,edi
    shr ecx,3
    jz x_small_low
    shl eax,8
    or eax,0x41
    mov ecx,2
    jmp x_prefix
x_small_low:
    mov ecx,1
x_prefix:
    call emit
    mov eax,edx
    mov ecx,4
    call emit
    jmp const_done
x_wide:
    mov rdx,rax
    mov eax,edi
    and eax,7
    or eax,0xb8
    shl eax,8
    mov ecx,edi
    shr ecx,3
    or ecx,0x48
    or eax,ecx
    mov ecx,2
    call emit
    mov rax,rdx
    mov ecx,8
    call emit
    jmp const_done
arm_const:
    mov rdx,rax
    mov esi,0xd2800000
    mov r8d,4
arm_chunk:
    movzx eax,dx
    shl eax,5
    or eax,esi
    or eax,edi
    mov ecx,4
    /* Always emit first MOVZ, omit later zero MOVK chunks. */
    cmp r8d,4
    je arm_emit
    test dx,dx
    jz arm_skip
arm_emit:
    call emit
arm_skip:
    shr rdx,16
    cmp r8d,4
    jne arm_next
    mov esi,0xf2a00000
    jmp arm_step
arm_next:
    add esi,0x200000
arm_step:
    dec r8d
    jnz arm_chunk
const_done:
    cmp r14,3
    jbe next
    call push_slot
    jmp next
/* push/pop preserve edi,esi,rdx,r8; eax/ecx clobbered */
push_slot:
    cmp r15b,'a'
    je arm_push
    mov eax,edi
    and eax,7
    or eax,0x50
    shl eax,8
    or eax,0x41
    mov ecx,2
    jmp emit
arm_push:
    mov eax,0xf81f0fe0
    or eax,edi
    mov ecx,4
    jmp emit
pop_slot:
    cmp r15b,'a'
    je arm_pop
    mov eax,edi
    and eax,7
    or eax,0x58
    shl eax,8
    or eax,0x41
    mov ecx,2
    jmp emit
arm_pop:
    mov eax,0xf84107e0
    or eax,edi
    mov ecx,4
    jmp emit
finish_ir:
    cmp r14,1
    jne invalid
    mov eax,0xc3
    mov ecx,1
    cmp r15b,'a'
    jne ret_emit
    mov eax,0xd65f03c0
    mov ecx,4
ret_emit:
    call emit
    mov rsi,rbx
    mov edx,1
read_eof:
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je read_eof
    test rax,rax
    js io_error
    jnz invalid
    lea rsi,[rbx+16]
    mov rdx,r12
    sub rdx,rsi
write_all:
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_all
    test rax,rax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jnz write_all
    xor edi,edi
    jmp finish
/* emit exactly ecx little-endian bytes of rax, preserving all other regs */
emit:
    push rdx
    lea rdx,[r12+rcx]
    cmp rdx,r13
    ja limit
emit_loop:
    mov [r12],al
    inc r12
    shr rax,8
    dec ecx
    jnz emit_loop
    pop rdx
    ret
read_exact:
    mov rsi,rbx
read_more:
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je read_more
    test rax,rax
    js io_error
    jz invalid
    add rsi,rax
    sub rdx,rax
    jnz read_more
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
xops: .byte 0x01,0x29,0x31,0x21,0x09
aops: .long 0x8b000000,0xcb000000,0xca000000,0x8a000000,0xaa000000
end:
