/* U1 Linux x86-64 native host, canonical flat ELF audit source. */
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
.include "kernel.S.inc"
host_read:
    xor eax,eax
    xor edi,edi
    syscall
    ret
host_write:
    mov eax,1
    mov edi,eax
    syscall
    ret
host_exit:
    mov eax,60
    syscall
end:
