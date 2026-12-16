/* Crystal B0/E0: fixed-base Linux ELF bridge, Linux x86-64 host. */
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
    /* argc=3, mode e/p/f, target x/a. */
    cmp qword ptr [rsp],3
    jne invalid
    mov rax,[rsp+16]
    movzx r15d,byte ptr [rax]
    cmp byte ptr [rax+1],0
    jne invalid
    mov rax,[rsp+24]
    cmp byte ptr [rax+1],0
    jne invalid
    movzx r12d,byte ptr [rax]
    cld
    sub rsp,4352
    mov rbp,rsp
    mov [rbp+56],r12
    mov eax,0x400142
    cmp r12b,'x'
    je target_ok
    cmp r12b,'a'
    jne invalid
    mov eax,0x400148
target_ok:
    mov [rbp+48],rax
    cmp r15b,'e'
    je emit_module
    cmp r15b,'p'
    je prepare_bundle
    cmp r15b,'f'
    jne invalid
    jmp finish_image
/* P: set the code base in a named bundle, with entry at module 0 offset 0. */
prepare_bundle:
    xor edi,edi
    xor r10d,r10d
    mov rsi,rbp
    mov edx,48
    call read_at
    movabs rax,0x0031504e4f52494e
    cmp [rbp],rax
    jne invalid
    mov rax,[rbp+16]
    test rax,rax
    jz set_base
    cmp rax,[rbp+48]
    jne invalid
set_base:
    mov rax,[rbp+48]
    mov [rbp+16],rax
    cmp qword ptr [rbp+24],0
    je invalid
    xor edi,edi
    call file_size
    mov [rbp+64],rax
    mov edi,48
    mov rax,[rbp+24]
    mov ecx,32
    call extent
    mov rdi,rax
    mov rax,[rbp+32]
    mov ecx,40
    call extent
    mov rdi,rax
    mov rax,[rbp+40]
    mov ecx,48
    call extent
    cmp rax,[rbp+64]
    ja invalid
    xor edi,edi
    mov r10d,48
    lea rsi,[rbp+128]
    mov edx,32
    call read_at
    cmp qword ptr [rbp+128],0
    je invalid
    mov rax,[rbp+136]
    test rax,rax
    jz invalid
    dec rax
    test rax,[rbp+136]
    jnz invalid
    test rax,[rbp+48]
    jnz invalid
    mov rsi,rbp
    mov edx,48
    call write_all
    xor edi,edi
    mov r12d,48
    mov r13,[rbp+64]
    call copy_range
    jmp success
/* E0: D1 output stdin, validated IR fd3, image budget u64 fd4. */
emit_module:
    mov edi,3
    xor r10d,r10d
    lea rsi,[rbp+128]
    mov edx,1
    call read_at
    mov al,[rbp+128]
    cmp al,[rbp+56]
    jne invalid
    mov edi,4
    call file_size
    cmp rax,8
    jne invalid
    mov edi,4
    xor r10d,r10d
    lea rsi,[rbp+88]
    mov edx,8
    call read_at
    xor edi,edi
    call file_size
    test rax,rax
    jz invalid
    cmp rax,65500
    ja limit
    mov [rbp+96],rax
    lea rsi,[rip+module_template]
    lea rdi,[rbp+256]
    mov ecx,48+192+16
    rep movsb
    /* Keep transient fields separate from the template. */
    jmp emit_header
/* F0: immutable L0 manifest stdin; linked RX bytes fd3;
   fd4 = RO size, initialized RW size, BSS size, RO + RW bytes. */
finish_image:
    xor edi,edi
    xor r10d,r10d
    mov rsi,rbp
    mov edx,40
    call read_at
    mov rax,[rbp+8]
    cmp rax,[rbp+48]
    jne invalid
    mov rax,[rbp+16]
    test rax,rax
    jz invalid
    cmp rax,[rbp]
    ja limit
    cmp qword ptr [rbp+56],'a'
    jne code_aligned
    test al,3
    jnz invalid
code_aligned:
    mov [rbp+96],rax
    mov rax,[rbp]
    mov [rbp+88],rax
    mov edi,40
    mov rax,[rbp+24]
    mov ecx,8
    call extent
    mov rdi,rax
    mov rax,[rbp+32]
    mov ecx,24
    call extent
    add rax,[rbp+96]
    jc limit
    test rax,rax
    js limit
    mov [rbp+64],rax
    xor edi,edi
    call file_size
    cmp rax,[rbp+64]
    jne invalid
    mov edi,3
    call file_size
    cmp rax,[rbp+96]
    jne invalid
    mov edi,4
    xor r10d,r10d
    lea rsi,[rbp+104]
    mov edx,24
    call read_at
    mov rax,[rbp+104]
    test rax,rax
    jz invalid
    add rax,[rbp+112]
    jc limit
    add rax,24
    jc limit
    test rax,rax
    js limit
    mov [rbp+80],rax
    mov edi,4
    call file_size
    cmp rax,[rbp+80]
    jne invalid
    mov rax,[rbp+112]
    add rax,[rbp+120]
    jc limit
    test rax,rax
    jz invalid
    mov [rbp+72],rax
    /* Same mapped extent rule as G1d.6b, checked before output. */
    mov edx,4095
    cmp qword ptr [rbp+56],'x'
    je page_ready
    mov edx,65535
page_ready:
    mov rax,[rbp+48]
    sub rax,0x400000
    add rax,[rbp+96]
    jc limit
    call align_page
    add rax,[rbp+104]
    jc limit
    call align_page
    add rax,[rbp+72]
    jc limit
    call align_page
    cmp rax,[rbp+88]
    ja limit
    movabs rcx,0x7fffc00000
    cmp rax,rcx
    ja limit
    mov rax,[rbp+56]
    mov [rbp],rax
    mov rax,[rbp+88]
    mov [rbp+8],rax
    mov rax,[rbp+96]
    mov [rbp+16],rax
    mov rax,[rbp+104]
    mov [rbp+24],rax
    mov rax,[rbp+112]
    mov [rbp+32],rax
    mov rax,[rbp+120]
    mov [rbp+40],rax
    mov rsi,rbp
    mov edx,48
    call write_all
    mov edi,3
    xor r12d,r12d
    mov r13,[rbp+96]
    call copy_range
    mov edi,4
    mov r12d,24
    mov r13,[rbp+80]
    call copy_range
    jmp success
emit_header:
    /* template in buffer, fields in frame below buffer. */
    mov rax,[rbp+88]
    mov [rbp+264],rax
    mov rax,[rbp+48]
    mov [rbp+272],rax
    mov rax,[rbp+96]
    mov [rbp+336],rax
    mov ecx,14
    cmp qword ptr [rbp+56],'x'
    je emit_ready
    test al,3
    jnz invalid
    mov ecx,16
    mov qword ptr [rbp+312],4
    mov qword ptr [rbp+448],4
    mov qword ptr [rbp+488],4
    lea rsi,[rip+caller_a]
    lea rdi,[rbp+496]
    mov ecx,16
    rep movsb
    mov ecx,16
emit_ready:
    mov [rbp+304],rcx
    lea rsi,[rbp+256]
    lea rdx,[rcx+240]
    call write_all
    xor edi,edi
    xor r12d,r12d
    mov r13,[rbp+96]
    call copy_range
success:
    xor edi,edi
    jmp exit
align_page:
    add rax,rdx
    jc limit
    mov rcx,rdx
    not rcx
    and rax,rcx
    ret
extent:
    mul rcx
    test rdx,rdx
    jnz limit
    add rax,rdi
    jc limit
    test rax,rax
    js limit
    ret
file_size:
    mov eax,8
    xor esi,esi
    mov edx,2
    syscall
    test rax,rax
    js io_error
    ret
/* fd edi, absolute range [r12,r13). */
copy_range:
    mov r14d,edi
copy_loop:
    cmp r12,r13
    je copy_done
    mov rbx,r13
    sub rbx,r12
    mov eax,4096
    cmp rbx,rax
    cmova rbx,rax
    mov r10,r12
    lea rsi,[rbp+256]
    mov rdx,rbx
    mov edi,r14d
    call read_at
    lea rsi,[rbp+256]
    mov rdx,rbx
    call write_all
    add r12,rbx
    jmp copy_loop
copy_done:
    ret
read_at:
    mov eax,17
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
    jmp exit
limit:
    mov edi,3
    jmp exit
io_error:
    mov edi,1
exit:
    mov eax,60
    syscall
module_template:
.ascii "NIRONP1\0"
.quad 0,0,2,2,1
.quad 14,1,1,1,0,16,1,0
.quad 0
.ascii "entry"
.zero 27
.quad 0
.ascii "answer"
.zero 26
.quad 5
.ascii "answer"
.zero 26
.quad 1
.byte 0x48,0x83,0xec,8,0xe8,0,0,0,0,0x48,0x83,0xc4,8,0xc3,0,0
caller_a:
.byte 0xfd,0x7b,0xbf,0xa9,0,0,0,0x94,0xfd,0x7b,0xc1,0xa8,0xc0,3,0x5f,0xd6
end:
