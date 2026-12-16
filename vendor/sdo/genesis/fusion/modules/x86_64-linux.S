/* NiCE-Fusion L1: indexed module bundle to a prelaid L0 manifest. */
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

/* After the signature, the header shares L0 field offsets. */
.equ BUDGET,0
.equ BASE,8
.equ MODULES,16
.equ SYMBOLS,24
.equ RELOCS,32
.equ SYMTAB,40
.equ RELTAB,48
.equ DATA,56
.equ FILE_END,64
.equ RAW_CURSOR,72
.equ START,80
.equ PREVIOUS,88
.equ SYM_END,96
.equ REL_END,104
.equ PATCH_END,112
.equ CHUNK,120
.equ MODULE,128
.equ RECORD,160
.equ BUFFER,192
.equ BLOCK,4096
.equ FRAME,BUFFER+BLOCK

entry:
    cld
    sub rsp,FRAME
    mov rbx,rsp
    xor r10d,r10d
    lea rsi,[rbx+RECORD]
    mov edx,8
    call read_at
    movabs rax,0x00314d4e4f52494e   /* NIRONM1 followed by NUL. */
    cmp rax,[rbx+RECORD]
    jne invalid
    mov rsi,rbx
    mov edx,40
    call read_at
    mov eax,8                       /* lseek(stdin,0,SEEK_END) */
    xor edi,edi
    xor esi,esi
    mov edx,2
    syscall
    test rax,rax
    js io_error
    mov [rbx+FILE_END],rax

    mov edi,48
    mov rax,[rbx+MODULES]
    mov ecx,32
    call table_end
    mov [rbx+SYMTAB],rax
    mov rax,[rbx+SYMBOLS]
    mov ecx,8
    call table_end
    mov [rbx+RELTAB],rax
    mov rax,[rbx+RELOCS]
    mov ecx,24
    call table_end
    mov [rbx+DATA],rax
    cmp rax,[rbx+FILE_END]
    ja invalid

    xor ebp,ebp                     /* Validate before writing. */
pass:
    mov r13d,48
    mov r14,[rbx+SYMTAB]
    mov r15,[rbx+RELTAB]
    mov rax,[rbx+DATA]
    mov [rbx+RAW_CURSOR],rax
    xor r12d,r12d                   /* Aligned end of the preceding module. */
module_loop:
    cmp r13,[rbx+SYMTAB]
    je pass_end
    mov r10,r13
    lea rsi,[rbx+MODULE]
    mov edx,32
    call read_at
    add r13,32
    mov [rbx+PREVIOUS],r12
    mov rcx,[rbx+MODULE+8]           /* Positive power-of-two alignment. */
    test rcx,rcx
    jz invalid
    dec rcx
    test rcx,[rbx+MODULE+8]
    jnz invalid
    mov rax,[rbx+BASE]
    add rax,r12                     /* Previous end was checked against BASE. */
    neg rax
    and rax,rcx
    add r12,rax
    jc limit
    mov [rbx+START],r12
    add r12,[rbx+MODULE]
    jc limit
    cmp r12,[rbx+BUDGET]
    ja limit
    mov rax,r12
    add rax,[rbx+BASE]
    jc limit

    mov rdi,r14
    mov rax,[rbx+MODULE+16]
    mov ecx,8
    call table_end
    cmp rax,[rbx+RELTAB]
    ja invalid
    mov [rbx+SYM_END],rax
    mov rdi,r15
    mov rax,[rbx+MODULE+24]
    mov ecx,24
    call table_end
    cmp rax,[rbx+DATA]
    ja invalid
    mov [rbx+REL_END],rax
    cmp ebp,3
    je emit_payload
    cmp ebp,2
    je skip_symbols

symbol_loop:
    cmp r14,[rbx+SYM_END]
    je symbols_done
    mov r10,r14
    lea rsi,[rbx+RECORD]
    mov edx,8
    call read_at
    mov rax,[rbx+RECORD]
    cmp rax,[rbx+MODULE]
    ja invalid
    add r14,8
    test ebp,ebp
    jz symbol_loop
    add rax,[rbx+START]
    mov [rbx+RECORD],rax
    lea rsi,[rbx+RECORD]
    mov edx,8
    call write_all
    jmp symbol_loop
skip_symbols:
    mov r14,[rbx+SYM_END]
symbols_done:
    cmp ebp,1
    je next_module
    mov qword ptr [rbx+PATCH_END],0
reloc_loop:
    cmp r15,[rbx+REL_END]
    je next_module
    mov r10,r15
    lea rsi,[rbx+RECORD]
    mov edx,24
    call read_at
    mov rax,[rbx+RECORD]
    cmp rax,[rbx+PATCH_END]
    jb invalid
    mov rcx,[rbx+RECORD+8]
    cmp rcx,[rbx+SYMBOLS]
    jae invalid
    mov rcx,[rbx+RECORD+16]
    cmp rcx,18
    ja invalid
    mov edx,4
    test ecx,ecx
    jnz relative_width
    mov edx,8
relative_width:
    cmp ecx,2
    jne check_patch
    mov edx,1
check_patch:
    add rdx,rax
    jc invalid
    cmp rdx,[rbx+MODULE]
    ja invalid
    mov [rbx+PATCH_END],rdx
    add r15,24
    test ebp,ebp
    jz reloc_loop
    add rax,[rbx+START]
    mov [rbx+RECORD],rax
    lea rsi,[rbx+RECORD]
    mov edx,24
    call write_all
    jmp reloc_loop

emit_payload:
    mov rax,[rbx+START]
    sub rax,[rbx+PREVIOUS]
    jz emit_raw
    /* Use the same chunk buffer for zero padding and raw bytes. */
    lea rdi,[rbx+BUFFER]
    mov rdx,rax
    xor eax,eax
    mov ecx,BLOCK/8
    rep stosq
    mov rax,rdx
    xor r8d,r8d
    call emit_chunks
emit_raw:
    mov rax,[rbx+MODULE]
    mov r8d,1
    call emit_chunks
next_module:
    mov r14,[rbx+SYM_END]
    mov r15,[rbx+REL_END]
    cmp ebp,3
    je module_loop                  /* emit_chunks advanced RAW_CURSOR. */
    mov rax,[rbx+RAW_CURSOR]
    add rax,[rbx+MODULE]
    jc limit
    cmp rax,[rbx+FILE_END]
    ja invalid
    mov [rbx+RAW_CURSOR],rax
    jmp module_loop

pass_end:
    test ebp,ebp
    jnz next_pass
    cmp r14,[rbx+RELTAB]
    jne invalid
    cmp r15,[rbx+DATA]
    jne invalid
    mov rax,[rbx+RAW_CURSOR]
    cmp rax,[rbx+FILE_END]
    jne invalid
    mov rax,[rbx+DATA]
    sub rax,[rbx+SYMTAB]            /* L0 table size excludes module directory. */
    add rax,40
    add rax,r12
    jc limit
    test rax,rax
    js limit
    mov [rbx+MODULES],r12
    mov rsi,rbx
    mov edx,40
    call write_all
next_pass:
    inc ebp
    cmp ebp,4
    jb pass
    xor edi,edi
    jmp finish

/* count in rax; scale in rcx; append to offset in rdi. */
table_end:
    mul rcx
    test rdx,rdx
    jnz limit
    add rax,rdi
    jc limit
    test rax,rax
    js limit
    mov rdi,rax
    ret

/* rax: count to emit. r8d: copy raw on second call, zero on first. */
emit_chunks:
    mov r9,rax
chunk_loop:
    test r9,r9
    jz chunks_done
    mov edx,BLOCK
    cmp r9,rdx
    cmovb rdx,r9
    mov [rbx+CHUNK],rdx
    lea rsi,[rbx+BUFFER]
    test r8d,r8d
    jz write_chunk
    mov r10,[rbx+RAW_CURSOR]
    call read_at
    mov rdx,[rbx+CHUNK]
    add [rbx+RAW_CURSOR],rdx
    lea rsi,[rbx+BUFFER]
write_chunk:
    call write_all
    sub r9,[rbx+CHUNK]
    jmp chunk_loop
chunks_done:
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
