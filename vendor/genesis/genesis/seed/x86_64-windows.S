/* Flat PE32+ seed; use GNU as/objcopy for audit, not bootstrap. */
.intel_syntax noprefix
.text
image:
.short 0x5a4d
.org 0x3c
.long 0x80
.org 0x80
.long 0x4550
.short 0x8664,2
.long 0,0,0
.short 240,0x23
.short 0x20b
.byte 0,0
.long 0x200,0x200,0
.long 0x1000,0x1000
.quad 0x140000000
.long 0x1000,0x200
.short 6,0,0,0,6,0
.long 0,0x3000,0x200,0
.short 3,0x100
.quad 0x10000,0x1000,0x10000,0x1000
.long 0,16
.quad 0
.long 0x2000,40
.zero 80
.long 0x2000+iat-idata,48
.zero 24
.ascii ".text\0\0\0"
.long code_end-code,0x1000,0x200,0x200,0,0
.short 0,0
.long 0x60000020
.ascii ".idata\0\0"
.long idata_end-idata,0x2000,0x200,0x400,0,0
.short 0,0
.long 0xc0000040
.org 0x200
code:
    sub rsp,88
    mov r12d,-1
    xor r13d,r13d
    mov ecx,-10
    call [rip+getstd+0xe00]
    test rax,rax
    jz io_error
    cmp rax,-1
    je io_error
    mov r14,rax
    mov ecx,-11
    call [rip+getstd+0xe00]
    test rax,rax
    jz io_error
    cmp rax,-1
    je io_error
    mov r15,rax
read_byte:
    mov rcx,r14
    lea rdx,[rsp+40]
    mov r8d,1
    lea r9,[rsp+44]
    mov qword ptr [rsp+32],0
    call [rip+readfile+0xe00]
    test eax,eax
    jnz read_ok
    call [rip+geterror+0xe00]
    cmp eax,109
    je eof
    jmp io_error
read_ok:
    cmp dword ptr [rsp+44],0
    je eof
    movzx eax,byte ptr [rsp+40]
    test r13d,r13d
    jz normal
    cmp al,10
    jne read_byte
    xor r13d,r13d
    jmp read_byte
normal:
    cmp al,35
    je comment
    cmp al,32
    je read_byte
    cmp al,9
    jb invalid
    cmp al,13
    jbe read_byte
    sub eax,48
    cmp eax,9
    jbe nibble
    movzx eax,byte ptr [rsp+40]
    or eax,32
    sub eax,97
    cmp eax,5
    ja invalid
    add eax,10
    jmp nibble
comment:
    mov r13d,1
    jmp read_byte
nibble:
    cmp r12d,-1
    jne low
    mov r12d,eax
    jmp read_byte
low:
    shl r12d,4
    or eax,r12d
    mov byte ptr [rsp+40],al
    mov r12d,-1
    mov rcx,r15
    lea rdx,[rsp+40]
    mov r8d,1
    lea r9,[rsp+44]
    mov qword ptr [rsp+32],0
    call [rip+writefile+0xe00]
    test eax,eax
    jz io_error
    cmp dword ptr [rsp+44],1
    jne io_error
    jmp read_byte
eof:
    cmp r12d,-1
    jne invalid
    xor ecx,ecx
    jmp finish
io_error:
    mov ecx,1
    jmp finish
invalid:
    mov ecx,2
finish:
    call [rip+exitprocess+0xe00]
    ud2
code_end:
.org 0x400
idata:
.long 0x2000+lookup-idata,0,0,0x2000+dll-idata,0x2000+iat-idata
.zero 20
lookup:
.quad 0x2000+n_getstd-idata,0x2000+n_read-idata,0x2000+n_write-idata,0x2000+n_error-idata,0x2000+n_exit-idata,0
iat:
getstd: .quad 0x2000+n_getstd-idata
readfile: .quad 0x2000+n_read-idata
writefile: .quad 0x2000+n_write-idata
geterror: .quad 0x2000+n_error-idata
exitprocess: .quad 0x2000+n_exit-idata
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
.org 0x600
