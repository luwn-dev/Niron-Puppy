/* V6: causal scratch layout and checked initialization. */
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
/* Buffer: 24 + 64*24 + 64*48; 64*48 state; 64*8 closure. */
.equ STATE,4640
.equ CLOSURE,7712
.equ READ_SEEN,8224
.equ EVENT_BASE,8232
.equ EXTENT,8240
.equ FRAME,8248
entry:
    sub rsp,FRAME
    mov rbx,rsp
    mov rsi,rbx
    mov edx,24
    call read_exact
    cmp qword ptr [rbx],4096
    ja limit
    mov r12,[rbx+8]
    mov r13,[rbx+16]
    test r12,r12
    jz invalid
    test r13,r13
    jz invalid
    cmp r12,64
    ja limit
    cmp r13,64
    ja limit
    imul rax,r12,24
    lea rsi,[rbx+24]
    lea rcx,[rsi+rax]
    mov [rbx+EVENT_BASE],rcx
    imul rdx,r13,48
    add rdx,rax
    call read_exact
    lea rsi,[rbx+READ_SEEN]
    mov edx,1
eof:
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je eof
    test rax,rax
    js io_error
    jnz invalid
    mov qword ptr [rbx+READ_SEEN],0
    mov qword ptr [rbx+EXTENT],0
    xor r14d,r14d
    lea rbp,[rbx+24]
    lea rdi,[rbx+STATE]
descriptors:
    mov rax,[rbp] # N
    mov rcx,[rbp+8] # W
    mov r8,[rbp+16] # alignment
    test rax,rax
    jz invalid
    test rcx,rcx
    jz invalid
    cmp rcx,64
    ja invalid
    test r8,r8
    jz invalid
    lea rdx,[r8-1]
    test r8,rdx
    jnz invalid
    cmp r8,4096
    ja limit
    mul rcx
    test rdx,rdx
    jnz limit
    mov rdx,rax
    shr rax,3
    and edx,7
    cmp edx,1
    sbb rax,-1
    cmp rax,[rbx]
    ja limit
    mov [rdi],rax
    mov [rdi+8],r8
    xor eax,eax
    mov [rdi+16],rax
    mov [rdi+24],rax
    mov [rdi+32],rax
    add rdi,48
    add rbp,24
    inc r14
    cmp r14,r12
    jb descriptors
    xor r14d,r14d
    mov r15d,1
    mov r9,[rbx+EVENT_BASE]
next_event:
    mov rax,[r9]
    lea rdx,[r15-1]
    not rdx
    test rax,rdx
    jnz invalid
    xor r8d,r8d
closure:
    test rax,rax
    jz closed
    bsf rcx,rax
    or r8,[rbx+CLOSURE+rcx*8]
    lea rdx,[rax-1]
    and rax,rdx
    jmp closure
closed:
    mov rax,r8
    or rax,r15
    mov [rbx+CLOSURE+r14*8],rax
    mov rdx,[r9+8]
    mov rcx,[r9+16]
    test rdx,rdx
    jnz domain_op
    or rcx,[r9+24]
    or rcx,[r9+32]
    or rcx,[r9+40]
    jnz invalid
    jmp advance
domain_op:
    cmp rdx,4
    ja invalid
    test rcx,rcx
    jz invalid
    cmp rcx,r12
    ja invalid
    imul rax,rcx,48
    lea rdi,[rbx+STATE-48+rax]
    cmp rdx,3
    je acquire
    mov rax,[rdi+32]
    test rax,r8
    jz invalid
    cmp qword ptr [rdi+24],0
    jne invalid
    mov [rdi+32],r15
    cmp rdx,4
    je release
    cmp rcx,[r9+24]
    jne invalid
    imul rax,rcx,24
    lea rsi,[rbx+rax]
    mov r10,[r9+32]
    cmp r10,[rsi]
    jae invalid
    mov r11,[r9+40]
    cmp rdx,1
    je read_value
    mov rcx,[rsi+8]
    cmp rcx,64
    je advance
    shr r11,cl
    test r11,r11
    jnz invalid
    jmp advance
acquire:
    cmp qword ptr [rdi+32],0
    jne invalid
    mov rax,[r9+24]
    or rax,[r9+32]
    or rax,[r9+40]
    jnz invalid
    mov [rdi+16],r8
    mov [rdi+32],r15
    jmp advance
release:
    mov rax,[r9+24]
    or rax,[r9+32]
    or rax,[r9+40]
    jnz invalid
    mov [rdi+24],r15
    jmp advance
read_value:
    test r11,r11
    jnz invalid
    cmp qword ptr [rbx+READ_SEEN],0
    jne invalid
    mov qword ptr [rbx+READ_SEEN],1
    # Fresh scratch semantics: same domain and index must have been written.
    mov rsi,[rbx+EVENT_BASE]
find_write:
    cmp rsi,r9
    je invalid
    cmp qword ptr [rsi+8],2
    jne next_write
    cmp [rsi+16],rcx
    jne next_write
    cmp [rsi+32],r10
    je advance
next_write:
    add rsi,48
    jmp find_write
advance:
    add r9,48
    shl r15,1
    inc r14
    cmp r14,r13
    jb next_event
    cmp qword ptr [rbx+READ_SEEN],1
    jne invalid
    lea rdi,[rbx+STATE]
    mov rcx,r12
check_released:
    cmp qword ptr [rdi+24],0
    je invalid
    add rdi,48
    dec rcx
    jnz check_released
    # Greedy first fit with causal disjointness.
    lea rbp,[rbx+STATE]
    xor r14d,r14d
place:
    xor r15d,r15d
restart:
    mov rax,r15
    add rax,[rbp]
    jc limit
    cmp rax,[rbx]
    ja limit
    lea rdi,[rbx+STATE]
scan:
    cmp rdi,rbp
    je placed
    mov rdx,[rbp+16]
    test rdx,[rdi+24]
    jnz next_region
    mov rdx,[rdi+16]
    test rdx,[rbp+24]
    jnz next_region
    cmp rax,[rdi+40]
    jbe next_region
    mov rdx,[rdi+40]
    add rdx,[rdi]
    cmp r15,rdx
    jae next_region
    mov rcx,[rbp+8]
    dec rcx
    add rdx,rcx
    not rcx
    and rdx,rcx
    mov r15,rdx
    jmp restart
next_region:
    add rdi,48
    jmp scan
placed:
    mov [rbp+40],r15
    cmp rax,[rbx+EXTENT]
    jbe convert
    mov [rbx+EXTENT],rax
convert:
    imul rdx,r14,24
    lea rdi,[rbx+24+rdx]
    mov rax,[rdi]
    mov rcx,[rdi+8]
    mov [rdi],r15
    mov [rdi+8],rax
    mov [rdi+16],rcx
    add rbp,48
    inc r14
    cmp r14,r12
    jb place
    mov rax,[rbx+EXTENT]
    mov [rbx],rax
    imul rdx,r13,48
    imul rax,r12,24
    lea rdx,[rdx+rax+24]
    mov rsi,rbx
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
read_exact:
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
