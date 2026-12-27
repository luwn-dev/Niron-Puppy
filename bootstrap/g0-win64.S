# Apache-2.0. Adapted from Genesis 92e2b2c, genesis/seed/x86_64-windows.S.
/* Flat PE32+ seed; use GNU as/objcopy for audit, not bootstrap. */
.intel_syntax noprefix
.text
image:
.short 0x5a4d
.org 0x3c
.long 0x80
.org 0x80
.long 0x4550
.short 0x8664,1
.long 0,0,0
.short 240,0x23
.short 0x20b
.byte 0,0
.long 0x200,0,0
.long 0x1000,0x1000
.quad 0x140000000
.long 0x1000,0x200
.short 6,0,0,0,6,0
.long 0,0x2000,0x200,0
.short 3,0x100
.quad 0x10000,0x1000,0x10000,0x1000
.long 0,16
.quad 0
.long 0x1000+idata-code,40
.zero 80
.long 0x1000+iat-code,48
.zero 24
.ascii ".text\0\0\0"
.long idata_end-code,0x1000,0x200,0x200,0,0
.short 0,0
.long 0x60000020
.org 0x200
# One 512-byte RX section including the normal import table. All RIP-relative
# calls use the actual IAT labels. Win64 alignment, 32 bytes shadow space,
# 8 bytes fifth argument, 8 bytes for the byte and the DWORD count.
code:
    sub rsp,56
    mov bl,-1
    mov ecx,-10
    call [rip+getstd]
    test rax,rax
    jz error
    cmp rax,-1
    je error
    mov rsi,rax
    mov ecx,-11
    call [rip+getstd]
    test rax,rax
    jz error
    cmp rax,-1
    je error
    mov rdi,rax
newline:
    xor ebp,ebp
read:
    mov rcx,rsi
    lea rdx,[rsp+40]
    mov r8d,1
    lea r9,[rsp+44]
    mov qword ptr [rsp+32],0
    call [rip+readfile]
    test eax,eax
    jnz received
    call [rip+geterror]
    cmp eax,109                 # ERROR_BROKEN_PIPE at input EOF
    je eof
error:
    mov ecx,1
    jmp finish
eof:
    xor ecx,ecx
    cmp bl,-1
    je finish
invalid:
    mov ecx,2
finish:
    call [rip+exitprocess]
    ud2
received:
    cmp dword ptr [rsp+44],0
    je eof
    mov al,[rsp+40]
    cmp al,10
    je newline
    test ebp,ebp
    jnz read
    cmp al,35
    je comment
    cmp al,32
    je read
    sub al,9
    cmp al,4
    jbe read
    sub al,39                   # ASCII digit minus 48
    cmp al,9
    jbe digit
    sub al,17                   # normalize A..F and a..f
    and al,0xdf
    cmp al,5
    ja invalid
    add al,10
digit:
    cmp bl,-1
    je high
    shl bl,4
    or al,bl
    mov [rsp+40],al
    mov bl,-1
    mov rcx,rdi
    lea rdx,[rsp+40]
    mov r8d,1
    lea r9,[rsp+44]
    mov qword ptr [rsp+32],0
    call [rip+writefile]
    test eax,eax
    jz error
    cmp dword ptr [rsp+44],1
    jne error
    jmp read
high:
    mov bl,al
    jmp read
comment:
    mov ebp,1
    jmp read
.balign 8,0

idata:
.long 0x1000+lookup-code,0,0,0x1000+dll-code,0x1000+iat-code
.zero 20
lookup:
.quad 0x1000+n_getstd-code,0x1000+n_read-code,0x1000+n_write-code,0x1000+n_error-code,0x1000+n_exit-code,0
iat:
getstd: .quad 0x1000+n_getstd-code
readfile: .quad 0x1000+n_read-code
writefile: .quad 0x1000+n_write-code
geterror: .quad 0x1000+n_error-code
exitprocess: .quad 0x1000+n_exit-code
.quad 0
dll: .asciz "KERNEL32.dll"
.balign 2
n_getstd: .short 0
.asciz "GetStdHandle"
.balign 2
n_read: .short 0
.asciz "ReadFile"
.balign 2
n_write: .short 0
.asciz "WriteFile"
.balign 2
n_error: .short 0
.asciz "GetLastError"
.balign 2
n_exit: .short 0
.asciz "ExitProcess"
idata_end:
.org 0x400
