/* T0: checked compile-time packed bits/index serialization. */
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
    sub rsp,32
    mov rbx,rsp
    mov edx,25
    call read_exact
    movzx eax,byte ptr [rbx]
    mov r12,[rbx+1] # cardinality or bit width
    mov r13,[rbx+9] # number of elements
    mov rbp,[rbx+17] # output byte budget
    cmp al,'i'
    je index_type
    cmp al,'b'
    jne invalid
    test r12,r12
    jz invalid
    cmp r12,64
    ja invalid
    mov r14d,r12d
    xor r12d,r12d # bits mode, no separate cardinality
    jmp budget
index_type:
    test r12,r12
    jz invalid
    xor r14d,r14d
    lea rax,[r12-1]
    test rax,rax
    jz budget
    bsr r14,rax
    inc r14
budget:
    mov rax,r13
    mul r14
    test rdx,rdx
    jnz limit
    mov rdx,rax
    shr rax,3
    and edx,7
    cmp edx,1
    sbb rax,-1 # ceil(bits/8)
    cmp rax,rbp
    ja limit
    xor r15d,r15d # accumulator low byte; bit position in upper byte
next:
    test r13,r13
    jz eof
    mov edx,8
    call read_exact
    mov r8,[rbx]
    test r12,r12
    jz bits_check
    cmp r8,r12
    jae invalid
    jmp pack
bits_check:
    cmp r14,64
    je pack
    mov rax,r8
    mov ecx,r14d
    shr rax,cl
    test rax,rax
    jnz invalid
pack:
    mov r9d,r14d
    test r9d,r9d
    jz element_done
bit_loop:
    mov eax,r8d
    and eax,1
    mov ecx,r15d
    shr ecx,8
    shl eax,cl
    or r15d,eax
    add r15d,256
    shr r8,1
    cmp r15d,2048
    jb next_bit
    call write_byte
    xor r15d,r15d
next_bit:
    dec r9d
    jnz bit_loop
element_done:
    dec r13
    jmp next
eof:
    mov rsi,rbx
    mov edx,1
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je eof
    test rax,rax
    js io_error
    jnz invalid
    test r15d,r15d
    jz success
    call write_byte
success:
    xor edi,edi
    jmp finish
write_byte:
    mov [rbx],r15b
    mov rsi,rbx
write_more:
    mov edx,1
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_more
    cmp rax,1
    jne io_error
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
end:
