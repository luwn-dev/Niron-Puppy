/* P2: NIRONP1 -> NIRONP2. In-place disk heapsort of symbol IDs.
 * Linux x86-64, no heap. stdin immutable; stdout new regular O_RDWR file.
 * Discard output on any failure. P1/L1/L0 validate downstream contracts. */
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
    cld
    sub rsp,4352
    mov rbp,rsp
    /* header 0..47, symbols 48, relocations 56, index 64,
       file length 80, pair ranks 112/120, IDs 128/136,
       pair names 144/176, copy/stat buffer 256. */
    xor r10d,r10d
    mov rsi,rbp
    mov edx,48
    call read_input
    movabs rax,0x0031504e4f52494e
    cmp [rbp],rax
    jne invalid
    mov eax,8
    xor edi,edi
    xor esi,esi
    mov edx,2
    syscall
    test rax,rax
    js io_error
    mov [rbp+80],rax
    mov edi,48
    mov rax,[rbp+24]
    mov ecx,32
    call extent
    mov [rbp+48],rax
    mov rdi,rax
    mov rax,[rbp+32]
    mov ecx,40
    call extent
    mov [rbp+56],rax
    mov rdi,rax
    mov rax,[rbp+40]
    mov ecx,48
    call extent
    mov [rbp+64],rax
    /* Whole output extent, including extra IDs, must fit signed offsets. */
    mov rax,[rbp+32]
    mov ecx,8
    mul rcx
    test rdx,rdx
    jnz limit
    add rax,[rbp+80]
    jc limit
    test rax,rax
    js limit
    /* Require O_RDWR, reject O_APPEND (Linux pwrite append behaviour). */
    mov eax,72
    mov edi,1
    mov esi,3
    syscall
    test rax,rax
    js io_error
    and eax,0x403
    cmp eax,2
    jne invalid
    mov eax,5
    mov edi,1
    lea rsi,[rbp+256]
    syscall
    test rax,rax
    js io_error
    mov eax,[rbp+280]
    and eax,0xf000
    cmp eax,0x8000
    jne invalid
    /* Reject nonempty/aliased output and reset its position. */
    mov eax,8
    mov edi,1
    xor esi,esi
    mov edx,2
    syscall
    test rax,rax
    js io_error
    jnz invalid
    xor r12d,r12d
validate_symbols:
    cmp r12,[rbp+32]
    je emit_prefix
    mov rax,r12
    lea rsi,[rbp+144]
    call read_name
    lea rsi,[rbp+144]
    call validate_name
    inc r12
    jmp validate_symbols
emit_prefix:
    movabs rax,0x0032504e4f52494e
    mov [rbp],rax
    mov rsi,rbp
    mov edx,48
    call write_all
    mov r12d,48
    mov r13,[rbp+64]
    call copy_range
    xor r12d,r12d
init_ids:
    cmp r12,[rbp+32]
    je heapify_begin
    mov [rbp+128],r12
    lea rsi,[rbp+128]
    mov edx,8
    call write_all
    inc r12
    jmp init_ids
heapify_begin:
    mov r13,[rbp+32]
    mov r12,r13
    shr r12,1
heapify:
    test r12,r12
    jz extract
    dec r12
    call sift
    jmp heapify
extract:
    cmp r13,1
    jbe verify_begin
    dec r13
    xor eax,eax
    mov rcx,r13
    call load_pair
    call swap_last
    xor r12d,r12d
    call sift
    jmp extract
verify_begin:
    mov r12d,1
verify_order:
    cmp r12,[rbp+32]
    jae emit_payload
    lea rax,[r12-1]
    mov rcx,r12
    call compare_positions
    jae invalid
    inc r12
    jmp verify_order
emit_payload:
    /* pwrite/pread did not change stdout's position after the ID table. */
    mov r12,[rbp+64]
    mov r13,[rbp+80]
    call copy_range
    xor edi,edi
    jmp finish
/* r12 root, r13 heap size. Max heap, iterative. */
sift:
    mov r14,r12
sift_loop:
    mov rax,r13
    shr rax,1
    cmp r14,rax
    jae sift_done
    lea r15,[r14*2+1]
    lea rcx,[r15+1]
    cmp rcx,r13
    jae selected
    mov rax,r15
    call compare_positions
    jae selected
    inc r15
selected:
    mov rax,r14
    mov rcx,r15
    call compare_positions
    jae sift_done
    call swap_last
    mov r14,r15
    jmp sift_loop
sift_done:
    ret
/* rax,rcx ranks. Save both IDs and ranks for optional swap. */
load_pair:
    mov [rbp+112],rax
    mov [rbp+120],rcx
    lea r10,[rax*8]
    add r10,[rbp+64]
    lea rsi,[rbp+128]
    mov edx,8
    mov edi,1
    call read_at
    mov rax,[rbp+120]
    lea r10,[rax*8]
    add r10,[rbp+64]
    lea rsi,[rbp+136]
    mov edx,8
    mov edi,1
    jmp read_at
compare_positions:
    call load_pair
    mov rax,[rbp+128]
    lea rsi,[rbp+144]
    call read_name
    mov rax,[rbp+136]
    lea rsi,[rbp+176]
    call read_name
    lea rsi,[rbp+144]
    lea rdi,[rbp+176]
    mov ecx,32
    repe cmpsb
    ret
swap_last:
    mov rax,[rbp+112]
    lea r10,[rax*8]
    add r10,[rbp+64]
    lea rsi,[rbp+136]
    mov edx,8
    call write_at
    mov rax,[rbp+120]
    lea r10,[rax*8]
    add r10,[rbp+64]
    lea rsi,[rbp+128]
    mov edx,8
    jmp write_at
/* rax symbol ID, rsi destination. */
read_name:
    cmp rax,[rbp+32]
    jae invalid
    imul r10,rax,40
    add r10,[rbp+48]
    add r10,8
    mov edx,32
    jmp read_input
validate_name:
    cmp byte ptr [rsi],0
    je invalid
    mov ecx,32
    xor edi,edi
name_loop:
    mov al,[rsi]
    test al,al
    jz name_zero
    test edi,edi
    jnz invalid
    cmp al,'.'
    je name_next
    cmp al,'_'
    je name_next
    cmp al,'0'
    jb invalid
    cmp al,'9'
    jbe name_next
    cmp al,'A'
    jb invalid
    cmp al,'Z'
    jbe name_next
    cmp al,'a'
    jb invalid
    cmp al,'z'
    ja invalid
    jmp name_next
name_zero:
    mov edi,1
name_next:
    inc rsi
    dec ecx
    jnz name_loop
    ret
extent:
    mul rcx
    test rdx,rdx
    jnz limit
    add rax,rdi
    jc limit
    test rax,rax
    js limit
    cmp rax,[rbp+80]
    ja invalid
    ret
copy_range:
    cmp r12,r13
    je copy_end
    mov rbx,r13
    sub rbx,r12
    mov eax,4096
    cmp rbx,rax
    cmova rbx,rax
    mov r10,r12
    lea rsi,[rbp+256]
    mov rdx,rbx
    call read_input
    lea rsi,[rbp+256]
    mov rdx,rbx
    call write_all
    add r12,rbx
    jmp copy_range
copy_end:
    ret
read_input:
    xor edi,edi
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
write_at:
    mov edi,1
write_at_loop:
    mov eax,18
    syscall
    cmp rax,-4
    je write_at_loop
    test rax,rax
    jle io_error
    add rsi,rax
    add r10,rax
    sub rdx,rax
    jnz write_at_loop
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
