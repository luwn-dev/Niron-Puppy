/* NiCE-Fusion Link L0: seekable prelaid flat image, bounded scratch. */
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
/* header: budget, base, code size, symbol count, relocation count. */
.equ BUF,128
.equ FRAME,4224
entry:
    sub rsp,FRAME
    mov rbx,rsp
    xor r10d,r10d
    mov rsi,rbx
    mov edx,40
    call read_at
    mov r12,[rbx+16]
    cmp r12,[rbx]
    ja limit
    mov rax,[rbx+8]
    add rax,r12
    jc limit
    mov rax,[rbx+24]
    mov rcx,8
    mul rcx
    test rdx,rdx
    jnz limit
    add rax,40
    jc limit
    mov [rbx+40],rax
    mov rax,[rbx+32]
    mov ecx,24
    mul rcx
    test rdx,rdx
    jnz limit
    add rax,[rbx+40]
    jc limit
    mov [rbx+48],rax
    add rax,r12
    jc limit
    test rax,rax
    js limit
    mov r13,rax
    mov eax,8
    xor edi,edi
    xor esi,esi
    mov edx,2
    syscall
    test rax,rax
    js io_error
    cmp rax,r13
    jne invalid
    mov r14d,40
symbol_loop:
    cmp r14,[rbx+40]
    je validate
    mov r10,r14
    lea rsi,[rbx+56]
    mov edx,8
    call read_at
    cmp [rbx+56],r12
    ja invalid
    add r14,8
    jmp symbol_loop
validate:
    xor ebp,ebp
pass:
    mov r14,[rbx+40]
    xor r15d,r15d
reloc_loop:
    cmp r14,[rbx+48]
    je pass_end
    mov r10,r14
    lea rsi,[rbx+64]
    mov edx,24
    call read_at
    mov r13,[rbx+64]
    cmp r13,r15
    jb invalid
    mov rax,[rbx+72]
    cmp rax,[rbx+24]
    jae invalid
    lea r10,[rax*8+40]
    lea rsi,[rbx+56]
    mov edx,8
    call read_at
    mov rax,[rbx+56]
    cmp rax,r12
    ja invalid
    mov rcx,[rbx+80]
    mov edx,4
    cmp rcx,18
    ja invalid
    test ecx,ecx
    jz absolute
    cmp ecx,2
    je relative8
    cmp ecx,1
    je relative32
    mov r8,[rbx+8]
    or r8,r13
    or r8,rax
    test r8b,3
    jnz invalid
    sub rax,r13
    sar rax,2
    cmp ecx,5
    jae conditional
    cmp rax,-33554432
    jl invalid
    cmp rax,33554431
    jg invalid
    and eax,0x03ffffff
    or eax,0x14000000
    cmp ecx,4
    jne field
    or eax,0x80000000
    jmp field
conditional:
    cmp rax,-262144
    jl invalid
    cmp rax,262143
    jg invalid
    and eax,0x7ffff
    shl eax,5
    sub ecx,5
    or eax,ecx
    or eax,0x54000000
    jmp field
absolute:
    add rax,[rbx+8]
    mov edx,8
    jmp field
relative8:
    mov edx,1
relative32:
    sub rax,r13
    jo invalid
    sub rax,rdx
    jo invalid
    cmp edx,1
    jne check32
    cmp rax,-128
    jl invalid
    cmp rax,127
    jg invalid
    jmp field
check32:
    movsxd rcx,eax
    cmp rax,rcx
    jne invalid
field:
    mov rcx,r13
    add rcx,rdx
    jc invalid
    cmp rcx,r12
    ja invalid
    mov [rbx+88],rcx
    mov [rbx+96],rax
    mov [rbx+104],rdx
    test ebp,ebp
    jz advance
    call copy_gap
    lea rsi,[rbx+96]
    mov rdx,[rbx+104]
    call write_all
advance:
    mov r15,[rbx+88]
    add r14,24
    jmp reloc_loop
pass_end:
    test ebp,ebp
    jnz final_gap
    inc ebp
    jmp pass
final_gap:
    mov r13,r12
    call copy_gap
    xor edi,edi
    jmp finish
copy_gap:
    cmp r15,r13
    je gap_done
    mov rdx,r13
    sub rdx,r15
    mov eax,4096
    cmp rdx,rax
    cmova rdx,rax
    mov [rbx+112],rdx
    mov r10,[rbx+48]
    add r10,r15
    lea rsi,[rbx+BUF]
    call read_at
    lea rsi,[rbx+BUF]
    mov rdx,[rbx+112]
    call write_all
    add r15,[rbx+112]
    jmp copy_gap
gap_done:
    ret
read_at:
    mov eax,17
    xor edi,edi
    syscall
    cmp rax,-4
    je read_at
    test rax,rax
    js io_error
    jz invalid
    add rsi,rax
    add r10,rax
    sub rdx,rax
    jnz read_at
    ret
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
