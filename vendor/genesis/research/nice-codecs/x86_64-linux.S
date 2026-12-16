/* Research kernels, SysV x86-64. Trusted internal buffers, dense ranks 0..20.
   rdi=input, rsi=output, rdx=record count. Return encoded byte count.
   Decode input is encoder output with 3 accessible zero guard bytes.
   Output for encoders needs worst-case bound.
   No allocation or external calls. Not an untrusted wire parser. */
.intel_syntax noprefix
.text
.global prefix_encode,prefix_decode,mask_encode,mask_decode,block_encode,block_decode,plain_copy
.type prefix_encode,@function
prefix_encode:
    xor r8d,r8d
    xor r9d,r9d
    mov rax,rsi
    test rdx,rdx
    jz .pe_done
.pe_next:
    movzx r10d,word ptr [rdi]
    add rdi,2
    mov r11d,r10d
    and r10d,255
    shr r11d,8
    shl r10d,1
    mov ecx,9
    test r11d,r11d
    jz .pe_add
    shl r10d,5
    lea r10d,[r10d+r11d*2+1]
    mov ecx,14
.pe_add:
    xchg ecx,r9d
    shl r10d,cl
    or r8d,r10d
    add r9d,ecx
.pe_flush:
    mov [rsi],r8b
    inc rsi
    shr r8d,8
    sub r9d,8
    cmp r9d,8
    jae .pe_flush
    dec rdx
    jnz .pe_next
    test r9d,r9d
    jz .pe_done
    mov [rsi],r8b
    inc rsi
.pe_done:
    sub rsi,rax
    mov rax,rsi
    ret
.size prefix_encode,.-prefix_encode
.type prefix_decode,@function
prefix_decode:
    mov rax,rdi
    xor ecx,ecx
    test rdx,rdx
    jz .pd_done
.pd_next:
    mov r8d,[rdi] /* up to 3 guard bytes may be read */
    shr r8d,cl
    test r8b,1
    jnz .pd_marker
    shr r8d,1
    movzx r8d,r8b
    add ecx,9
    jmp .pd_store
.pd_marker:
    mov r9d,r8d
    shr r9d,1
    and r9d,31
    shl r9d,8
    shr r8d,6
    movzx r8d,r8b
    or r8d,r9d
    add ecx,14
.pd_store:
    mov [rsi],r8w
    add rsi,2
    mov r9d,ecx
    shr r9d,3
    add rdi,r9
    and ecx,7
    dec rdx
    jnz .pd_next
.pd_done:
    sub rdi,rax
    xor eax,eax
    test ecx,ecx
    setne al
    add rax,rdi
    ret
.size prefix_decode,.-prefix_decode
/* NiCE-M8: groups of up to 8. Flag byte, k payload bytes, one rank byte
   per flagged record. Tail k determined from record count. */
.type mask_encode,@function
mask_encode:
    push rbx
    mov rax,rsi
    test rdx,rdx
    jz .me_done
.me_block:
    mov r8,rsi
    inc rsi
    mov r9d,8
    cmp rdx,r9
    cmovb r9,rdx
    lea r10,[rsi+r9]
    sub rdx,r9
    xor r11d,r11d
    mov ebx,1
.me_next:
    movzx ecx,word ptr [rdi]
    mov [rsi],cl
    test ch,ch
    jz .me_raw
    or r11d,ebx
    shr ecx,8
    mov [r10],cl
    inc r10
.me_raw:
    shl ebx,1
    inc rsi
    add rdi,2
    dec r9d
    jnz .me_next
    mov [r8],r11b
    mov rsi,r10
    test rdx,rdx
    jnz .me_block
.me_done:
    sub rsi,rax
    mov rax,rsi
    pop rbx
    ret
.size mask_encode,.-mask_encode
.type mask_decode,@function
mask_decode:
    mov rax,rdi
    test rdx,rdx
    jz .md_done
.md_block:
    movzx r11d,byte ptr [rdi]
    inc rdi
    mov r9d,8
    cmp rdx,r9
    cmovb r9,rdx
    lea r10,[rdi+r9]
    sub rdx,r9
.md_next:
    movzx ecx,byte ptr [rdi]
    shr r11d,1
    jnc .md_raw
    movzx r8d,byte ptr [r10]
    shl r8d,8
    or ecx,r8d
    inc r10
.md_raw:
    mov [rsi],cx
    add rsi,2
    inc rdi
    dec r9d
    jnz .md_next
    mov rdi,r10
    test rdx,rdx
    jnz .md_block
.md_done:
    sub rdi,rax
    mov rax,rdi
    ret
.size mask_decode,.-mask_decode
/* NiCE-B5/64: five payload bytes, base-21 category rank in 3 bytes.
   Fixed 8-byte block, zero padding in the final partial block. */
.type block_encode,@function
block_encode:
    mov rax,rsi
    test rdx,rdx
    jz .be_done
.be_block:
    mov qword ptr [rsi],0
    mov r8d,5
    cmp rdx,r8
    cmovb r8,rdx
    sub rdx,r8
    xor r9d,r9d
    xor r10d,r10d
.be_next:
    movzx ecx,word ptr [rdi]
    mov [rsi+r10],cl
    shr ecx,8
    imul r9d,r9d,21
    add r9d,ecx
    add rdi,2
    inc r10d
    dec r8d
    jnz .be_next
    mov [rsi+5],r9w
    shr r9d,16
    mov [rsi+7],r9b
    add rsi,8
    test rdx,rdx
    jnz .be_block
.be_done:
    sub rsi,rax
    mov rax,rsi
    ret
.size block_encode,.-block_encode
.type block_decode,@function
block_decode:
    mov r11,rdx
    mov r10,rdi
    mov ecx,21
    test r11,r11
    jz .bd_done
.bd_block:
    mov r8d,5
    cmp r11,r8
    cmovb r8,r11
    sub r11,r8
    lea r9,[rsi+r8*2]
    mov eax,[rdi+4]
    shr eax,8
.bd_next:
    xor edx,edx
    div ecx
    dec r8d
    shl edx,8
    mov dl,[rdi+r8]
    mov [rsi+r8*2],dx
    test r8d,r8d
    jnz .bd_next
    mov rsi,r9
    add rdi,8
    test r11,r11
    jnz .bd_block
.bd_done:
    mov rax,rdi
    sub rax,r10
    ret
.size block_decode,.-block_decode
.type plain_copy,@function
plain_copy:
    mov rax,rdx
    add rax,rax
    mov rcx,rdx
    xchg rdi,rsi
    cld
    rep movsw
    ret
.size plain_copy,.-plain_copy
.section .note.GNU-stack,"",@progbits
