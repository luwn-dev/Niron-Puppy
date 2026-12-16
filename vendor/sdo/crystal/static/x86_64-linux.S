/* Native bounded section packer, x86-64 Linux. */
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
    sub rsp,0x28000
    cld
    mov rbx,rsp
    lea r8,[rbx+0x24000]
    mov r9,r8
read_more:
    lea rdx,[r8+14252]
    sub rdx,r9
    jz limit
    xor eax,eax
    xor edi,edi
    mov rsi,r9
    syscall
    cmp rax,-4
    je read_more
    test rax,rax
    js io_error
    jz validate
    add r9,rax
    jmp read_more
validate:
    mov rax,r9
    sub rax,r8
    cmp rax,11
    jb invalid
    movzx r12d,byte ptr [r8]
    movzx r13d,word ptr [r8+1]
    movzx r14d,word ptr [r8+3]
    movzx r15d,word ptr [r8+5]
    movzx ebp,word ptr [r8+7]
    test r13d,r13d
    jz invalid
    cmp r13d,4000
    ja limit
    test r14d,r14d
    jz invalid
    cmp r14d,4096
    ja limit
    lea edx,[r15+rbp]
    test edx,edx
    jz invalid
    cmp edx,4096
    ja limit
    movzx ecx,word ptr [r8+9]
    cmp ecx,256
    ja limit
    mov [rbx+0x23000],ecx
    lea edx,[r13+r14]
    lea edx,[rdx+r15+11]
    lea edx,[rdx+rcx*8]
    cmp rax,rdx
    jne invalid
    cmp r12b,'x'
    je init
    cmp r12b,'w'
    je init
    cmp r12b,'a'
    jne invalid
    test r13d,3
    jnz invalid
init:
    add r8,11
    mov rdi,rbx
    xor eax,eax
    mov ecx,0x23000/8
    rep stosq
    cmp r12b,'w'
    je pe
    lea rsi,[rip+elf_template]
    mov rdi,rbx
    mov ecx,232
    rep movsb
    lea rsi,[rip+stub_x]
    mov edx,stub_x_end-stub_x
    cmp r12b,'a'
    jne elf_stub
    mov word ptr [rbx+18],183
    lea rsi,[rip+stub_a]
    mov edx,stub_a_end-stub_a
elf_stub:
    mov ecx,edx
    rep movsb
    add edx,r13d
    mov r10d,edx # .text size
    add edx,232
    mov [rbx+96],rdx
    mov [rbx+104],rdx
    mov [rbx+152],r14
    mov [rbx+160],r14
    mov [rbx+208],r15
    lea eax,[r15+rbp]
    mov [rbx+216],rax
    mov rsi,r8
    mov ecx,r13d
    rep movsb
    lea rdi,[rbx+0x10000]
    mov ecx,r14d
    rep movsb
    lea rdi,[rbx+0x20000]
    mov ecx,r15d
    rep movsb
    lea r9,[r15+0x20007]
    and r9,-8
    mov [rbx+40],r9
    lea rdi,[rbx+r9]
    lea rsi,[rip+sections]
    mov ecx,sections_end-sections
    rep movsb
    lea rdi,[rbx+r9]
    mov [rdi+64+32],r10
    mov [rdi+128+32],r14
    mov [rdi+192+32],r15
    lea rax,[r15+0x420000]
    mov [rdi+256+16],rax
    lea rax,[r15+0x20000]
    mov [rdi+256+24],rax
    mov [rdi+256+32],rbp
    lea rax,[r9+384]
    mov [rdi+320+24],rax
    lea edx,[r9+sections_end-sections]
    jmp output
pe:
    lea rsi,[rip+pe_template]
    mov rdi,rbx
    mov ecx,1024
    rep movsb
    lea rsi,[rip+stub_w]
    mov ecx,stub_w_end-stub_w
    rep movsb
    lea eax,[r13+stub_w_end-stub_w]
    mov [rbx+0x190],eax
    mov [rbx+0x1b8],r14d
    lea eax,[r15+rbp]
    mov [rbx+0x1e0],eax
    lea eax,[r15+511]
    and eax,-512
    mov [rbx+0x1e8],eax
    test eax,eax
    jnz pe_data
    mov dword ptr [rbx+0x1ec],0
    mov dword ptr [rbx+0x1fc],0xc0000080
pe_data:
    lea edx,[rax+0x2400]
    mov [rbx+0x214],edx
    add eax,4096+512
    mov [rbx+0xa0],eax # initialized raw data
    mov [rbx+0xa4],ebp
    mov rsi,r8
    mov ecx,r13d
    rep movsb
    lea rdi,[rbx+0x1400]
    mov ecx,r14d
    rep movsb
    lea rdi,[rbx+0x2400]
    mov ecx,r15d
    rep movsb
    lea rdi,[rbx+rdx]
    lea rsi,[rip+imports]
    mov ecx,512
    rep movsb
    add edx,512
output:
    # ABS64 relocations sorted by (source section, offset), nonoverlapping.
    mov [rbx+0x23008],edx
    mov r10d,[rbx+0x23000]
    lea rsi,[r8+r13]
    add rsi,r14
    add rsi,r15
    xor r11d,r11d
reloc_next:
    test r10d,r10d
    jz emit_image
    cmp word ptr [rsi+6],0
    jne invalid
    movzx eax,byte ptr [rsi]
    movzx edi,byte ptr [rsi+1]
    cmp eax,2
    ja invalid
    cmp edi,2
    ja invalid
    movzx ecx,word ptr [rsi+2]
    movzx edx,word ptr [rsi+4]
    mov r9d,eax
    shl r9d,16
    or r9d,ecx
    cmp r9d,r11d
    jb invalid
    lea r11d,[r9+8]
    lea r9d,[rcx+8]
    test eax,eax
    jz src_code
    cmp eax,1
    je src_ro
    cmp r9d,r15d
    ja invalid
    mov r9d,0x20000
    cmp r12b,'w'
    jne src_done
    mov r9d,0x2400
    jmp src_done
src_ro:
    cmp r9d,r14d
    ja invalid
    mov r9d,0x10000
    cmp r12b,'w'
    jne src_done
    mov r9d,0x1400
    jmp src_done
src_code:
    cmp r9d,r13d
    ja invalid
    mov r9d,232+stub_x_end-stub_x
    cmp r12b,'x'
    je src_done
    mov r9d,232+stub_a_end-stub_a
    cmp r12b,'a'
    je src_done
    mov r9d,1024+stub_w_end-stub_w
src_done:
    add r9,rbx
    add r9,rcx
    test edi,edi
    jz dst_code
    cmp edi,1
    je dst_ro
    lea eax,[r15+rbp]
    cmp edx,eax
    jae invalid
    mov eax,0x420000
    cmp r12b,'w'
    jne dst_done
    movabs rax,0x140003000
    jmp dst_done
dst_ro:
    cmp edx,r14d
    jae invalid
    mov eax,0x410000
    cmp r12b,'w'
    jne dst_done
    movabs rax,0x140002000
    jmp dst_done
dst_code:
    cmp edx,r13d
    jae invalid
    mov eax,0x400000+232+stub_x_end-stub_x
    cmp r12b,'x'
    je dst_done
    mov eax,0x400000+232+stub_a_end-stub_a
    cmp r12b,'a'
    je dst_done
    movabs rax,0x140001000+stub_w_end-stub_w
dst_done:
    add rax,rdx
    mov [r9],rax
    add rsi,8
    dec r10d
    jmp reloc_next
emit_image:
    mov edx,[rbx+0x23008]
    mov rsi,rbx
write_more:
    test edx,edx
    jz success
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_more
    test rax,rax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jmp write_more
success:
    xor edi,edi
    jmp finish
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
stub_x:
    movabs rdi,0x410000
    movabs rsi,0x420000
    .byte 0xe8,9,0,0,0,0x89,0xc7,0xb8,60,0,0,0,0x0f,0x05
stub_x_end:
stub_a:
    .long 0x90000080,0x90000101,0x94000003,0xd2800ba8,0xd4000001
stub_a_end:
stub_w:
    movabs rcx,0x140002000
    movabs rdx,0x140003000
    .byte 0x48,0x83,0xec,0x28,0xe8,10,0,0,0,0x89,0xc1,0xff,0x15
    .long 0x4038-(0x1000+37)
    .byte 0x0f,0x0b
stub_w_end:
elf_template:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x4000e8,64,0
.long 0
.short 64,56,3,64,6,5
.long 1,5
.quad 0,0x400000,0x400000,0,0,65536
.long 1,4
.quad 0x10000,0x410000,0x410000,0,0,65536
.long 1,6
.quad 0x20000,0x420000,0x420000,0,0,65536
sections:
.zero 64
.macro sh name,kind,flags,addr,off,sz,align
.long \name,\kind
.quad \flags,\addr,\off,\sz
.long 0,0
.quad \align,0
.endm
sh ntext-names,1,6,0x4000e8,232,0,4
sh nro-names,1,2,0x410000,0x10000,0,1
sh ndata-names,1,3,0x420000,0x20000,0,1
sh nbss-names,8,3,0,0,0,1
sh nstr-names,3,0,0,0,names_end-names,1
names:
.byte 0
ntext: .asciz ".text"
nro: .asciz ".rodata"
ndata: .asciz ".data"
nbss: .asciz ".bss"
nstr: .asciz ".shstrtab"
names_end:
sections_end:
pe_template:
.short 0x5a4d
.zero 0x3c-(.-pe_template)
.long 0x80
.zero 0x80-(.-pe_template)
.long 0x4550
.short 0x8664,4
.long 0,0,0
.short 240,0x23
.short 0x20b
.byte 0,0
.long 4096,0,0
.long 0x1000,0x1000
.quad 0x140000000
.long 4096,512
.short 6,0,0,0,6,0
.long 0,0x5000,1024,0
.short 3,0x100
.quad 0x100000,0x1000,0x100000,0x1000
.long 0,16
.quad 0
.long 0x4000,40
.zero 80
.long 0x4038,16
.zero 24
.ascii ".text\0\0\0"
.long 0,0x1000,4096,1024,0,0
.short 0,0
.long 0x60000020
.ascii ".rdata\0\0"
.long 0,0x2000,4096,0x1400,0,0
.short 0,0
.long 0x40000040
.ascii ".data\0\0\0"
.long 0,0x3000,0,0x2400,0,0
.short 0,0
.long 0xc0000040
.ascii ".idata\0\0"
.long 512,0x4000,512,0,0,0
.short 0,0
.long 0xc0000040
.zero 1024-(.-pe_template)
imports:
.long 0x4028,0,0,0x4048,0x4038
.zero 20
.quad 0x4056,0,0x4056,0
.asciz "KERNEL32.dll"
.byte 0
.short 0
.asciz "ExitProcess"
.zero 512-(.-imports)
end:
