/* Streaming ELF writer, fixed base, checked layout. No heap. */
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
    sub rsp,4608
    cld
    mov rbx,rsp
    lea rsi,[rbx+384]
    mov edx,48
    call read_exact
    mov r12,[rbx+384]
    mov r13,[rbx+400]
    mov r14,[rbx+408]
    mov r15,[rbx+416]
    mov rbp,[rbx+424]
    test r13,r13
    jz invalid
    test r14,r14
    jz invalid
    mov rax,r15
    add rax,rbp
    jc limit
    test rax,rax
    jz invalid
    mov [rbx+360],rax
    mov edx,4095
    mov ecx,34
    cmp r12,120
    je profile
    cmp r12,97
    jne invalid
    test r13b,3
    jnz invalid
    mov edx,65535
    mov ecx,40
profile:
    mov [rbx+344],rdx
    mov [rbx+352],rcx
    mov rax,r13
    add rax,rcx
    jc limit
    add rax,288
    jc limit
    mov [rbx+368],rax
    call align_page
    mov [rbx+328],rax
    add rax,r14
    jc limit
    call align_page
    mov [rbx+336],rax
    add rax,[rbx+360]
    jc limit
    call align_page
    cmp rax,[rbx+392]
    ja limit
    movabs rcx,0x7fffc00000
    cmp rax,rcx
    ja limit
    lea rsi,[rip+template]
    mov rdi,rbx
    mov ecx,288
    rep movsb
    mov rax,[rbx+368]
    mov [rbx+96],rax
    mov [rbx+104],rax
    mov rax,[rbx+344]
    inc rax
    mov [rbx+112],rax
    mov [rbx+168],rax
    mov [rbx+224],rax
    mov rax,[rbx+328]
    mov [rbx+128],rax
    add rax,0x400000
    mov [rbx+136],rax
    mov [rbx+144],rax
    mov [rbx+152],r14
    mov [rbx+160],r14
    mov rax,[rbx+336]
    mov [rbx+184],rax
    add rax,0x400000
    mov [rbx+192],rax
    mov [rbx+200],rax
    mov [rbx+208],r15
    mov rax,[rbx+360]
    mov [rbx+216],rax
    cmp r12,97
    je arm
    lea rsi,[rip+stub_x]
    mov ecx,34
    rep movsb
    mov rax,[rbx+136]
    mov [rbx+290],rax
    mov rax,[rbx+192]
    mov [rbx+300],rax
    jmp emit_header
arm:
    mov word ptr [rbx+18],183
    lea rsi,[rip+stub_a]
    mov ecx,40
    rep movsb
    mov rax,[rbx+136]
    mov [rbx+312],rax
    mov rax,[rbx+192]
    mov [rbx+320],rax # second ARM literal
emit_header:
    mov rsi,rbx
    mov edx,288
    add rdx,[rbx+352]
    call write_all
    mov r8,r13
    call copy_bytes
    mov r8,[rbx+328]
    sub r8,r13
    sub r8,[rbx+352]
    sub r8,288
    call zeros
    mov r8,r14
    call copy_bytes
    mov r8,[rbx+336]
    sub r8,[rbx+328]
    sub r8,r14
    call zeros
    mov r8,r15
    call copy_bytes
    lea rsi,[rbx+512]
    mov edx,1
trailing:
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je trailing
    test rax,rax
    js io_error
    jnz invalid
    xor edi,edi
    jmp finish
align_page:
    mov rdx,[rbx+344]
    add rax,rdx
    jc limit
    not rdx
    and rax,rdx
    ret
copy_bytes:
    test r8,r8
    jz copied
    mov r9d,4096
    cmp r8,r9
    cmovb r9,r8
    lea rsi,[rbx+512]
    mov rdx,r9
    call read_exact
    lea rsi,[rbx+512]
    mov rdx,r9
    call write_all
    sub r8,r9
    jmp copy_bytes
copied:
    ret
zeros:
    lea rdi,[rbx+512]
    xor eax,eax
    mov ecx,512
    rep stosq
zero_more:
    test r8,r8
    jz zero_done
    mov r9d,4096
    cmp r8,r9
    cmovb r9,r8
    lea rsi,[rbx+512]
    mov rdx,r9
    call write_all
    sub r8,r9
    jmp zero_more
zero_done:
    ret
read_exact:
    test rdx,rdx
    jz read_done
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je read_exact
    test rax,rax
    js io_error
    jz invalid
    add rsi,rax
    sub rdx,rax
    jmp read_exact
read_done:
    ret
write_all:
    test rdx,rdx
    jz write_done
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_all
    test rax,rax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jmp write_all
write_done:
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
stub_x:
    .byte 0x48,0xbf
    .quad 0
    .byte 0x48,0xbe
    .quad 0
    .byte 0xe8,9,0,0,0,0x89,0xc7,0xb8,60,0,0,0,0x0f,0x05
stub_a:
    .long 0x580000c0,0x580000e1,0x94000008,0xd2800ba8,0xd4000001,0xd503201f
    .quad 0,0
template:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x400120,64,0
.long 0
.short 64,56,4,0,0,0
.long 1,5
.quad 0,0x400000,0x400000,0,0,0
.long 1,4
.quad 0,0,0,0,0,0
.long 1,6
.quad 0,0,0,0,0,0
.long 0x6474e551,6
.quad 0,0,0,0,0,16
end:
