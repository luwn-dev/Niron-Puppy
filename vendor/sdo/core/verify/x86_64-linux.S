/* Native finite causal region certificate checker, Linux x86-64. */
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
/* Stack: 512 ancestor bytes, 1536 region bytes, 40 input bytes. */
entry:
    sub rsp,2088
    mov rbx,rsp
    lea rsi,[rbx+2048]
    mov edx,24
    call read_exact
    mov rbp,[rbx+2048] # arena budget
    mov r12,[rbx+2056] # region count
    mov r13,[rbx+2064] # event count
    cmp r12,64
    ja limit
    cmp r13,64
    ja limit
    xor r14d,r14d # preceding region end
    xor r15d,r15d
region_loop:
    cmp r15,r12
    je event_init
    lea rsi,[rbx+2048]
    mov edx,16
    call read_exact
    mov rax,[rbx+2048] # offset
    mov rdx,[rbx+2056] # size
    test rdx,rdx
    jz invalid
    cmp rax,r14
    jb invalid
    add rax,rdx
    jc limit
    cmp rax,rbp
    ja limit
    mov r14,rax
    lea rax,[r15+r15*2]
    lea rdi,[rbx+512+rax*8]
    mov [rdi],rdx
    xor eax,eax
    mov [rdi+8],rax # last event bit
    mov [rdi+16],rax # inactive
    inc r15
    jmp region_loop
event_init:
    mov r14d,1 # event identity bit
    xor r15d,r15d
event_loop:
    cmp r15,r13
    je final_regions
    lea rsi,[rbx+2048]
    mov edx,40
    call read_exact
    mov rax,[rbx+2048] # direct dependencies
    lea rdx,[r14-1]
    not rdx
    test rax,rdx # only earlier event IDs allowed
    jnz invalid
    xor r8d,r8d # transitive ancestors (not self)
closure:
    test rax,rax
    jz closure_done
    bsf rcx,rax
    or r8,[rbx+rcx*8]
    lea rdx,[rax-1]
    and rax,rdx
    jmp closure
closure_done:
    mov rax,r8
    or rax,r14
    mov [rbx+r15*8],rax
    mov rax,[rbx+2056] # opcode
    mov rcx,[rbx+2064] # region id
    mov rdx,[rbx+2072] # access offset
    mov r9,[rbx+2080] # access size
    test rax,rax
    jnz region_op
    or rcx,rdx
    or rcx,r9
    jnz invalid
    jmp advance
region_op:
    cmp rax,3
    ja invalid
    cmp rcx,r12
    jae invalid
    lea rcx,[rcx+rcx*2]
    lea rdi,[rbx+512+rcx*8]
    mov rcx,[rdi+8]
    test rcx,rcx
    jz state
    test r8,rcx
    jz invalid # causal dependence on prior region operation
state:
    cmp eax,2
    je access
    or rdx,r9
    jnz invalid
    cmp eax,1
    jne release
    cmp qword ptr [rdi+16],0
    jne invalid
    mov qword ptr [rdi+16],1
    jmp remember
release:
    cmp qword ptr [rdi+16],1
    jne invalid
    mov qword ptr [rdi+16],0
    jmp remember
access:
    cmp qword ptr [rdi+16],1
    jne invalid
    test r9,r9
    jz invalid
    add rdx,r9
    jc invalid
    cmp rdx,[rdi]
    ja invalid
remember:
    mov [rdi+8],r14
advance:
    shl r14,1
    inc r15
    jmp event_loop
final_regions:
    xor r15d,r15d
check_closed:
    cmp r15,r12
    je eof
    lea rax,[r15+r15*2]
    cmp qword ptr [rbx+528+rax*8],0
    jne invalid
    inc r15
    jmp check_closed
eof:
    lea rsi,[rbx+2048]
    mov edx,1
    xor eax,eax
    xor edi,edi
    syscall
    cmp rax,-4
    je eof
    test rax,rax
    js io_error
    jnz invalid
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
