/* NIRONP2 -> NIRONM1. Linux x86-64, no heap or hosted runtime.
 * Immutable seekable stdin; separate stdout. L1/L0 validate layout/fixups.
 */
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
    sub rsp, 4352
    mov rbp, rsp
    /* Header 0..47; table offsets 48/56/64; file length 88;
       key row 96, scan row 144, previous name 176, sorted ID 208,
       buffer 256. */
    xor r10d, r10d
    mov rsi, rbp
    mov edx, 48
    call read_at
    movabs rax, 0x0032504e4f52494e
    cmp [rbp], rax
    jne invalid
    mov eax, 8
    xor edi, edi
    xor esi, esi
    mov edx, 2
    syscall
    test rax, rax
    js io_error
    mov [rbp+88], rax
    mov edi, 48
    mov rax, [rbp+24]
    mov ecx, 32
    call extent
    mov [rbp+48], rax
    mov rdi, rax
    mov rax, [rbp+32]
    mov ecx, 40
    call extent
    mov [rbp+56], rax
    mov rdi, rax
    mov rax, [rbp+40]
    mov ecx, 48
    call extent
    mov [rbp+64], rax
    /* A sorted ID permutation follows the named relocation table. */
    mov rdi, rax
    mov rax, [rbp+32]
    mov ecx, 8
    call extent
    mov [rbp+72], rax
    /* S in-range IDs with strictly increasing referenced names prove
       uniqueness and complete coverage without a bitset or heap. */
    xor r12d, r12d
symbols_validate:
    cmp r12, [rbp+32]
    je relocs_begin
    mov rax, r12
    call read_sorted_symbol
    lea rsi, [rbp+144]
    call validate_name
    test r12, r12
    jz save_name
    lea rsi, [rbp+144]
    lea rdi, [rbp+176]
    mov ecx, 32
    repe cmpsb
    jbe invalid
save_name:
    lea rsi, [rbp+144]
    lea rdi, [rbp+176]
    mov ecx, 4
    rep movsq
    inc r12
    jmp symbols_validate
relocs_begin:
    xor r12d, r12d
relocs_validate:
    cmp r12, [rbp+40]
    je emit_header
    call read_reloc
    lea rsi, [rbp+104]
    call validate_name
    call lookup
    cmp qword ptr [rbp+136], 18
    ja invalid
    inc r12
    jmp relocs_validate
emit_header:
    movabs rax, 0x00314d4e4f52494e
    mov [rbp], rax
    mov rsi, rbp
    mov edx, 48
    call write_all
    mov r12d, 48
    mov r13, [rbp+48]
    call copy_range
    xor r12d, r12d
emit_symbols:
    cmp r12, [rbp+32]
    je emit_relocs_begin
    mov r10, r12
    imul r10, 40
    add r10, [rbp+48]
    lea rsi, [rbp+96]
    mov edx, 8
    call read_at
    lea rsi, [rbp+96]
    mov edx, 8
    call write_all
    inc r12
    jmp emit_symbols
emit_relocs_begin:
    xor r12d, r12d
emit_relocs:
    cmp r12, [rbp+40]
    je emit_payload
    call read_reloc
    call lookup
    mov [rbp+104], rax
    mov rax, [rbp+136]
    mov [rbp+112], rax
    lea rsi, [rbp+96]
    mov edx, 24
    call write_all
    inc r12
    jmp emit_relocs
emit_payload:
    mov r12, [rbp+72]
    mov r13, [rbp+88]
    call copy_range
    xor edi, edi
    jmp exit
/* Checked base + count * width. */
extent:
    mul rcx
    test rdx, rdx
    jnz limit
    add rax, rdi
    jc limit
    test rax, rax
    js limit
    cmp rax, [rbp+88]
    ja invalid
    ret
read_reloc:
    mov r10, r12
    imul r10, 48
    add r10, [rbp+56]
    lea rsi, [rbp+96]
    mov edx, 48
    jmp read_at
/* 1..32 ASCII [A-Za-z0-9_.], zero-padded if shorter. */
validate_name:
    cmp byte ptr [rsi], 0
    je invalid
    mov ecx, 32
    xor edi, edi
name_loop:
    mov al, [rsi]
    test al, al
    jz name_zero
    test edi, edi
    jnz invalid
    cmp al, '.'
    je name_next
    cmp al, '_'
    je name_next
    cmp al, '0'
    jb invalid
    cmp al, '9'
    jbe name_next
    cmp al, 'A'
    jb invalid
    cmp al, 'Z'
    jbe name_next
    cmp al, 'a'
    jb invalid
    cmp al, 'z'
    ja invalid
    jmp name_next
name_zero:
    mov edi, 1
name_next:
    inc rsi
    dec ecx
    jnz name_loop
    ret
/* Read sorted rank rax, check original ID, then load its name. */
read_sorted_symbol:
    lea r10, [rax*8]
    add r10, [rbp+64]
    lea rsi, [rbp+208]
    mov edx, 8
    call read_at
    mov r10, [rbp+208]
    cmp r10, [rbp+32]
    jae invalid
    imul r10, 40
    add r10, [rbp+48]
    add r10, 8
    lea rsi, [rbp+144]
    mov edx, 32
    jmp read_at
/* Binary search over the validated sorted permutation. */
lookup:
    xor r14d, r14d
    mov r15, [rbp+32]
lookup_loop:
    cmp r14, r15
    jae invalid
    mov rbx, r15
    sub rbx, r14
    shr rbx, 1
    add rbx, r14
    mov rax, rbx
    call read_sorted_symbol
    lea rsi, [rbp+104]
    lea rdi, [rbp+144]
    mov ecx, 32
    repe cmpsb
    je lookup_found
    jb lookup_left
    lea r14, [rbx+1]
    jmp lookup_loop
lookup_left:
    mov r15, rbx
    jmp lookup_loop
lookup_found:
    mov rax, [rbp+208]
    ret
/* Copy stdin [r12,r13) using a fixed 4096-byte buffer. */
copy_range:
    cmp r12, r13
    je copy_end
    mov rbx, r13
    sub rbx, r12
    mov eax, 4096
    cmp rbx, rax
    cmova rbx, rax
    mov r10, r12
    lea rsi, [rbp+256]
    mov rdx, rbx
    call read_at
    lea rsi, [rbp+256]
    mov rdx, rbx
    call write_all
    add r12, rbx
    jmp copy_range
copy_end:
    ret
read_at:
    mov eax, 17
    xor edi, edi
    syscall
    cmp rax, -4
    je read_at
    test rax, rax
    js io_error
    jz invalid
    add rsi, rax
    add r10, rax
    sub rdx, rax
    jnz read_at
    ret
write_all:
    mov eax, 1
    mov edi, 1
    syscall
    cmp rax, -4
    je write_all
    test rax, rax
    jle io_error
    add rsi, rax
    sub rdx, rax
    jnz write_all
    ret
invalid:
    mov edi, 2
    jmp exit
limit:
    mov edi, 3
    jmp exit
io_error:
    mov edi, 1
exit:
    mov eax, 60
    syscall
end:
