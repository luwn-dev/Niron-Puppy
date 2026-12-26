/* Apache-2.0. Puppy 220-byte strict G0, based on the Genesis G0
 * candidate in vendor/genesis/genesis/seed/experimental (Apache-2.0).
 * Linux x86-64. Normal non-overlapping ELF64 headers, one RX segment.
 * One private stack slot holds the byte. Exit 0/1/2 = OK/I/O/invalid. */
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
    push 1                   # one byte per syscall
    push rsp
    pop rsi
    pop rdx                  # RSI = RSP-8, inside the SysV red zone
    mov bl,-1
newline:
    xor ebp,ebp
read_byte:
    xor edi,edi
io:
    mov eax,edi              # read=stdin=0, write=stdout=1
    syscall
    cmp eax,-4               # retry EINTR, keeping fd, pointer and length
    je io
    cmp eax,edx
    je success
    ja io_error              # unsigned: negatives and oversized counts
    test bl,bl               # zero read: EOF. Zero write: BL=ff, EDI=1
    js finish
invalid:
    inc edx                  # length was one, now exit code two
io_error:
    mov edi,edx
finish:
    push 60
    pop rax
    syscall
success:
    test edi,edi
    jnz read_byte
    mov al,[rsi]
    cmp al,10
    je newline
    cmp al,35
    cmove ebp,edx
    test ebp,ebp
    jnz read_byte
    cmp al,32
    je read_byte
    sub al,9
    cmp al,4
    jbe read_byte
    sub al,39
    cmp al,9
    jbe nibble
    sub al,17                # map A..F and a..f to 0..5
    and al,0xdf
    cmp al,5
    ja invalid
    add al,10
nibble:
    xchg ebx,eax             # BL receives digit, AL receives old pending state
    shl al,4                 # CF = old bit 4: one only in sentinel ff
    jc read_byte
    or al,bl
    mov [rsi],al
    mov bl,-1
    mov edi,edx
    jmp io
end:
