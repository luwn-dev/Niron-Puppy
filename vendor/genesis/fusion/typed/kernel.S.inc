/* U1 fixed-record streaming kernel. Host read/write preserve RSI/RDX.
 * Host entry supplies 16-byte aligned RSP; no input-sized allocations. */
    cld
    sub rsp,64
    mov rbx,rsp
    mov rsi,rbx
    mov edx,24
    call read_block
    test eax,eax
    jz invalid
    movabs rax,0x0031554e4f52494e
    cmp [rbx],rax
    jne invalid
    mov r12,[rbx+8]
    mov r13,[rbx+16]
    cmp r13,1
    je next_row
    cmp r13,2
    jne invalid
next_row:
    mov rsi,rbx
    mov edx,16
    call read_block
    test eax,eax
    jz success
    cmp dword ptr [rbx+4],0
    jne invalid
    movzx eax,byte ptr [rbx]
    cmp eax,10
    ja invalid
    test eax,eax
    jz raw
    cmp eax,2
    jbe simple
    cmp byte ptr [rbx+3],0
    jne invalid
    movzx ecx,byte ptr [rbx+1]
    movzx edx,byte ptr [rbx+2]
    mov edi,15
    cmp r13,1
    je reg_limit
    mov edi,30
reg_limit:
    cmp ecx,edi
    ja invalid
    cmp edx,edi
    ja invalid
    cmp eax,10
    je immediate
    cmp qword ptr [rbx+8],0
    jne invalid
    cmp r13,1
    jne arm_reg
    /* x64 destination r/m, source reg. */
    lea rsi,[rip+x64_ops]
    mov al,[rsi+rax-3]
    mov [rbx+33],al
    mov eax,ecx
    shr eax,3
    mov edi,edx
    shr edi,3
    shl edi,2
    or eax,edi
    or eax,0x48
    mov [rbx+32],al
    and ecx,7
    and edx,7
    shl edx,3
    or ecx,edx
    or ecx,0xc0
    mov [rbx+34],cl
    mov edx,3
    jmp emit
arm_reg:
    lea rsi,[rip+arm_ops]
    mov eax,[rsi+rax*4-12]
    shl edx,16
    or eax,edx
    cmp byte ptr [rbx],3
    je arm_dst
    mov edi,ecx
    shl edi,5
    or eax,edi
    cmp byte ptr [rbx],9
    je arm_word
arm_dst:
    or eax,ecx
arm_word:
    mov [rbx+32],eax
    mov edx,4
    jmp emit
immediate:
    test edx,edx
    jnz invalid
    cmp r13,1
    jne arm_imm
    mov eax,ecx
    shr eax,3
    or eax,0x48
    mov [rbx+32],al
    and ecx,7
    or ecx,0xb8
    mov [rbx+33],cl
    mov rax,[rbx+8]
    mov [rbx+34],rax
    mov edx,10
    jmp emit
arm_imm:
    mov rax,[rbx+8]
    mov rdi,0xd2800000
    or edi,ecx
    xor r8d,r8d
arm_imm_loop:
    movzx edx,ax
    shl edx,5
    or edx,edi
    mov [rbx+r8*4+32],edx
    shr rax,16
    inc r8d
    cmp r8d,4
    je arm_imm_done
    mov edi,r8d
    shl edi,21
    or edi,0xf2800000
    or edi,ecx
    jmp arm_imm_loop
arm_imm_done:
    mov edx,16
    jmp emit
simple:
    cmp dword ptr [rbx],eax
    jne invalid
    cmp qword ptr [rbx+8],0
    jne invalid
    cmp r13,1
    jne arm_simple
    mov dl,0xc3
    cmp eax,1
    je simple_byte
    mov dl,0x90
simple_byte:
    mov [rbx+32],dl
    mov edx,1
    jmp emit
arm_simple:
    mov edx,0xd65f03c0
    cmp eax,1
    je arm_simple_word
    mov edx,0xd503201f
arm_simple_word:
    mov [rbx+32],edx
    mov edx,4
    jmp emit
raw:
    cmp word ptr [rbx+1],0
    jne invalid
    movzx edx,byte ptr [rbx+3]
    test edx,edx
    jz invalid
    cmp edx,8
    ja invalid
    /* Unused payload bytes must be zero (unique encoding). */
    mov rax,[rbx+8]
    mov [rbx+32],rax
    mov ecx,edx
    shl ecx,3
    cmp ecx,64
    je emit
    shr rax,cl
    test rax,rax
    jnz invalid
emit:
    sub r12,rdx
    jb limit
    lea rsi,[rbx+32]
write_block:
    call host_write
    cmp rax,-4
    je write_block
    test rax,rax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jnz write_block
    jmp next_row
/* 0 = EOF before any byte; 1 = complete; partial record = invalid.
 * Align before calling host adapter. R14 survives OS APIs. */
read_block:
    sub rsp,8
    mov r14,rdx
read_loop:
    call host_read
    cmp rax,-4
    je read_loop
    test rax,rax
    js io_error
    jz read_eof
    add rsi,rax
    sub rdx,rax
    jnz read_loop
    mov eax,1
    jmp read_done
read_eof:
    cmp rdx,r14
    jne invalid
    xor eax,eax
read_done:
    add rsp,8
    ret
success:
    xor edi,edi
    jmp host_exit
io_error:
    mov edi,1
    jmp host_exit
invalid:
    mov edi,2
    jmp host_exit
limit:
    mov edi,3
    jmp host_exit
x64_ops: .byte 0x89,0x01,0x29,0x31,0x21,0x09,0x39
arm_ops: .long 0xaa0003e0,0x8b000000,0xcb000000,0xca000000,0x8a000000,0xaa000000,0xeb00001f
