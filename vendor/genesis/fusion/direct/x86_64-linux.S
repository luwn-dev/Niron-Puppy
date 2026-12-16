/* NiCE-Fusion U0: binary expansion groups through upper NAS passes. */
.intel_syntax noprefix
.text
image:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x400000+entry-image,ph-image,0
.long 0
.short 64,56,1,0,0,0
ph:
.long 1,5
.quad 0,0x400000,0x400000,end-image,end-image,4096
/* 2 buffers + symbol table; two mode bytes after original NAS1 frame. */
entry:
    cmp qword ptr [rsp],2
    jne invalid
    mov rax,[rsp+16]
    movzx ecx,byte ptr [rax]
    cmp byte ptr [rax+1],0
    jne invalid
    xor edx,edx
    cmp ecx,97
    jne numeric
    mov ecx,51
    inc edx
numeric:
    sub ecx,48
    cmp ecx,3
    ja invalid
    sub rsp,139328
    mov rbx,rsp
    mov [rbx+139280],cl
    mov [rbx+139281],dl
    cld
    mov [rbx+139288],rbx
    lea rax,[rbx+65552]
    mov [rbx+139296],rax
    mov dword ptr [rbx+139308],0 # logical output position
    mov r12,rbx
read_more:
    lea rdx,[rbx+65537]
    sub rdx,r12
    jz limit
    xor eax,eax
    xor edi,edi
    mov rsi,r12
    syscall
    cmp eax,-4
    je read_more
    test eax,eax
    js io_error
    jz dispatch
    add r12,rax
    jmp read_more
dispatch:
    cmp byte ptr [rbx+139280],0
    je numeric_start
    mov r13,r12
    mov r12,[rbx+139288]
    mov r14,[rbx+139296]
    lea rax,[r14+65536]
    mov [rbx+139312],rax
    mov ebp,65536 # remaining virtual output budget
    xor r15d,r15d
next:
    cmp r12,r13
    je output
    mov al,[r12]
    inc r12
    cmp al,248
    jb text_next
    cmp byte ptr [rbx+139281],0
    je text_next
    cmp byte ptr [rbx+139280],3
    jne binary_group
text_next:
    cmp al,35
    je comment
    cmp al,32
    je next
    cmp al,9
    jb invalid
    cmp al,13
    jbe next
    lea r8,[r12-1]
scan:
    cmp r12,r13
    je token
    mov al,[r12]
    cmp al,35
    je token
    cmp al,32
    je token
    cmp al,9
    jb scan_more
    cmp al,13
    jbe token
scan_more:
    inc r12
    jmp scan
token:
    mov r9,r12
    sub r9,r8
    cmp byte ptr [rbx+139280],1
    je n1_token
    cmp byte ptr [rbx+139280],2
    je n2_token
    jmp n3_token
binary_group:
    # Produced only by the preceding private stage. Virtual length
    # accounts for the exact old sequence of raw HEX tokens.
    sub al,247
    movzx ecx,al
    mov rsi,r12
    add r12,rcx
    lea edx,[rcx+rcx*2]
    sub ebp,edx
    jb limit
    cmp byte ptr [rbx+139280],1
    je group_raw
    dec rsi
    inc ecx
    jmp group_copy
group_raw:
    add [rbx+139308],ecx
group_copy:
    mov rdi,r14
    rep movsb
    mov r14,rdi
    jmp next
n1_token:
    # All named 2-character forms start with !,% ,&, or colon.
    # Any other >= '0' initial byte cannot match a mnemonic.
    cmp r9,2
    jne n1_search
    cmp byte ptr [r8],48
    jb n1_search
    cmp byte ptr [r8],58
    jne n1_raw
n1_search:
    lea r10,[rip+n1_table]
n1_match:
    movzx edx,byte ptr [r10]
    mov eax,edx
    and eax,15
    jz n1_raw
    shr edx,4
    cmp r9,rax
    jb n1_advance
    cmp byte ptr [r10+1],0
    jne n1_prefix
    cmp r9,rax
    jne n1_advance
    jmp n1_compare
n1_prefix:
    cmp r9,rax
    je n1_advance
n1_compare:
    mov ecx,eax
    mov rsi,r8
    lea rdi,[r10+2]
    repe cmpsb
    jne n1_advance
    movzx r11d,byte ptr [r10+1]
    mov ecx,edx
    lea rsi,[r10+rax+2]
    test ecx,ecx
    jz b1_after_expand
    cmp byte ptr [rbx+139281],0
    jne b1_expand
    push rax
    # Every nonempty template contains 1..4 bytes and is followed by
    # at least four readable bytes in this static table.
    mov eax,[rsi]
    call emit_bytes
    pop rax
b1_after_expand:
    test r11d,r11d
    jz next
    add r8,rax
    sub r9,rax
    jmp n1_name
b1_expand:
    lea edx,[rcx+rcx*2]
    sub ebp,edx
    jb limit
    add [rbx+139308],ecx
    mov rdi,r14
    rep movsb
    mov r14,rdi
    jmp b1_after_expand
n1_advance:
    lea r10,[r10+rax+2]
    add r10,rdx
    jmp n1_match
n1_raw:
    cmp r9,2
    jne invalid
    movzx eax,byte ptr [r8]
    call n0_nibble
    mov edx,eax
    shl edx,4
    movzx eax,byte ptr [r8+1]
    call n0_nibble
    or eax,edx
    sub ebp,3
    jb limit
    cmp byte ptr [rbx+139281],0
    jne b1_raw
    lea rdx,[r14+3]
    mov ax,[r8]
    mov [r14],ax
    mov byte ptr [r14+2],32
    mov r14,rdx
    jmp next
b1_raw:
    mov [r14],al
    inc r14
    inc dword ptr [rbx+139308]
    jmp next
n1_name:
    cmp r9,31
    ja invalid
    xor ecx,ecx
n1_validate:
    mov al,[r8+rcx]
    cmp al,95
    je n1_valid_char
    cmp ecx,0
    je n1_letter
    cmp al,48
    jb n1_letter
    cmp al,57
    jbe n1_valid_char
n1_letter:
    or al,32
    cmp al,97
    jb invalid
    cmp al,122
    ja invalid
n1_valid_char:
    inc ecx
    cmp rcx,r9
    jb n1_validate
    xor r10d,r10d
n1_lookup:
    cmp r10d,r15d
    je n1_new_name
    mov eax,r10d
    shl eax,5
    lea rdi,[rbx+rax+131088]
    cmp [rdi],r9b
    jne n1_lookup_next
    inc rdi
    mov rsi,r8
    mov rcx,r9
    repe cmpsb
    je n1_emit_name
n1_lookup_next:
    inc r10d
    jmp n1_lookup
n1_new_name:
    cmp r15d,256
    jae limit
    mov eax,r15d
    shl eax,5
    lea rdi,[rbx+rax+131088]
    mov [rdi],r9b
    inc rdi
    mov rcx,r9
    mov rsi,r8
    rep movsb
    inc r15d
n1_emit_name:
    sub ebp,4
    jb limit
    cmp byte ptr [rbx+139281],0
    jne b1_name
    lea rdx,[r14+4]
    mov [r14],r11b
    mov eax,r10d
    shr eax,4
    lea rsi,[rip+digits]
    mov al,[rsi+rax]
    mov [r14+1],al
    and r10d,15
    mov al,[rsi+r10]
    mov [r14+2],al
    mov byte ptr [r14+3],32
    mov r14,rdx
    jmp next
b1_name:
    # Four-byte marker event: output offset u16, label u8, ASCII tag.
    # Producer maintains logical output position independently of raw cursor.
    mov rdi,[rbx+139312]
    sub rdi,4
    mov [rbx+139312],rdi
    mov edx,[rbx+139308]
    mov [rdi],dx
    mov [rdi+2],r10b
    mov [rdi+3],r11b
    cmp r11b,64
    je next
    mov eax,4
    cmp r11b,33
    jne b1_width
    mov eax,1
b1_width:
    add [rbx+139308],eax
    jmp next
n2_token:
    cmp r9,8
    jb passthrough
    lea r10,[rip+n2_ops]
n2_find_op:
    movzx eax,byte ptr [r10]
    test eax,eax
    jz passthrough
    cmp r9,rax
    jb n2_advance
    mov ecx,eax
    mov rsi,r8
    lea rdi,[r10+6]
    repe cmpsb
    jne n2_advance
    movzx r15d,byte ptr [r10+1]
    mov edi,[r10+2]
    add r8,rax
    mov r10d,edi
    cmp r15d,3
    jae n2_arm
    call xreg
    mov r11d,eax
    call comma
    cmp r15d,2
    je n2_ximm
    call xreg
    cmp r8,r12
    jne invalid
    mov edx,eax
    shr edx,3
    shl edx,2
    mov ecx,r11d
    shr ecx,3
    or edx,ecx
    or edx,0x48
    and eax,7
    shl eax,3
    and r11d,7
    or eax,r11d
    or al,0xc0
    shl eax,16
    shl r10d,8
    or eax,r10d
    or eax,edx
    mov ecx,3
    jmp emit
n2_ximm:
    mov rdx,r12
    sub rdx,r8
    cmp rdx,16
    jne invalid
    mov edi,r11d
    shr edi,3
    or edi,0x48
    and r11d,7
    or r11b,0xb8
    shl r11d,8
    or edi,r11d
    push rdi
    mov ecx,16
    call hexnum
    pop rdi
    push rax
    mov eax,edi
    mov ecx,2
    call emit_bytes
    pop rax
    mov ecx,8
    jmp emit
n2_arm:
    cmp r15d,6
    jae n2_armcmp
    call areg
    or r10d,eax
    call comma
    cmp r15d,4
    je n2_armimm
    call areg
    shl eax,5
    or r10d,eax
    call comma
    cmp r15d,5
    je n2_armaddi
    call areg
    shl eax,16
    or r10d,eax
    cmp r8,r12
    jne invalid
    jmp n2_armout
n2_armcmp:
    call areg
    shl eax,5
    or r10d,eax
    call comma
    cmp r15d,7
    je n2_armaddi
    call areg
    shl eax,16
    or r10d,eax
    cmp r8,r12
    jne invalid
    jmp n2_armout
n2_armimm:
    mov ecx,4
    call hexnum
    shl eax,5
    or r10d,eax
    jmp n2_armout
n2_armaddi:
    mov ecx,3
    call hexnum
    shl eax,10
    or r10d,eax
n2_armout:
    mov eax,r10d
    mov ecx,4
    jmp emit
n2_advance:
    lea r10,[r10+rax+6]
    jmp n2_find_op
n3_token:
    cmp r9,7
    jb passthrough
    mov eax,[r8]
    cmp eax,0x2e343678
    je n3_xop
    cmp eax,0x2e343661
    jne passthrough
    mov r15d,1
    cmp r9,10
    jb n3_op
    mov rax,[r8+2]
    mov rdx,0x3a64646170732e34 # 4.spadd:
    cmp rax,rdx
    je n3_sp_add
    mov rdx,0x3a62757370732e34 # 4.spsub:
    cmp rax,rdx
    je n3_sp_sub
    jmp n3_op
n3_sp_add:
    mov r10d,0x910003ff
    jmp n3_sp_adjust
n3_sp_sub:
    mov r10d,0xd10003ff
n3_sp_adjust:
    add r8,10
    mov ecx,3
    call hexnum
    test al,15
    jnz invalid
    shl eax,10
    or eax,r10d
    jmp n3_arm_emit
n3_xop:
    xor r15d,r15d
n3_op:
    mov eax,[r8+3]
    cmp eax,0x3a646c2e
    je n3_load
    cmp eax,0x3a74732e
    jne passthrough
    mov r10d,0x89
    jmp n3_operands
n3_load:
    mov r10d,0x8b
n3_operands:
    add r8,7
    call n3_reg
    mov r11d,eax
    call comma
    test r15d,r15d
    jz n3_base_reg
    mov rdx,r12
    sub rdx,r8
    cmp rdx,2
    jb invalid
    cmp word ptr [r8],0x7073
    jne n3_base_reg
    add r8,2
    mov eax,31
    jmp n3_base_done
n3_base_reg:
    call n3_reg
n3_base_done:
    mov r9d,eax
    call comma
    test r15d,r15d
    jnz n3_arm
    mov ecx,8
    call hexnum
    push rax
    mov eax,r9d
    shr eax,3
    mov edx,r11d
    shr edx,3
    shl edx,2
    or eax,edx
    or eax,0x48
    shl r10d,8
    or eax,r10d
    mov edx,r11d
    and edx,7
    shl edx,3
    or dl,0x80
    and r9d,7
    or edx,r9d
    shl edx,16
    or eax,edx
    mov ecx,3
    cmp r9d,4
    jne n3_xemit
    or eax,0x24000000
    inc ecx
n3_xemit:
    call emit_bytes
    pop rax
    mov ecx,4
    call emit_bytes
    jmp next
n3_arm:
    mov ecx,4
    call hexnum
    movsx eax,ax
    test eax,eax
    js n3_arm_unscaled
    test al,7
    jnz n3_arm_unscaled
    cmp eax,32760
    ja invalid
    shr eax,3
    shl eax,10
    shl r9d,5
    or eax,r9d
    or eax,r11d
    cmp r10b,0x8b
    jne n3_arm_store
    or eax,0xf9400000
    jmp n3_arm_emit
n3_arm_store:
    or eax,0xf9000000
    jmp n3_arm_emit
n3_arm_unscaled:
    cmp eax,-256
    jl invalid
    cmp eax,255
    jg invalid
    and eax,0x1ff
    shl eax,12
    shl r9d,5
    or eax,r9d
    or eax,r11d
    cmp r10b,0x8b
    jne n3_arm_unscaled_store
    or eax,0xf8400000
    jmp n3_arm_emit
n3_arm_unscaled_store:
    or eax,0xf8000000
n3_arm_emit:
    mov ecx,4
    call emit_bytes
    jmp next
n3_reg:
    test r15d,r15d
    jnz areg
    jmp xreg
passthrough:
    lea eax,[r9+1]
    sub ebp,eax
    jb limit
    mov rcx,r9
    mov rsi,r8
    mov rdi,r14
    rep movsb
    # F8..FF-starting text cannot be a recognized instruction, label
    # or valid HEX pair. Normalize only the private token start.
    cmp byte ptr [rbx+139281],0
    je pass_space
    cmp byte ptr [r14],248
    jb pass_space
    mov byte ptr [r14],247
pass_space:
    mov byte ptr [rdi],32
    lea r14,[rdi+1]
    jmp next
xreg:
    mov edi,114
    mov esi,15
    jmp reg
areg:
    mov edi,120
    mov esi,30
reg:
    cmp r8,r12
    jae invalid
    movzx eax,byte ptr [r8]
    cmp eax,edi
    jne invalid
    inc r8
    cmp r8,r12
    jae invalid
    movzx eax,byte ptr [r8]
    sub eax,48
    cmp eax,9
    ja invalid
    inc r8
    cmp r8,r12
    je reg_done
    movzx edx,byte ptr [r8]
    sub edx,48
    cmp edx,9
    ja reg_done
    test eax,eax
    jz invalid
    imul eax,eax,10
    add eax,edx
    inc r8
reg_done:
    cmp eax,esi
    ja invalid
    ret
comma:
    cmp r8,r12
    jae invalid
    cmp byte ptr [r8],44
    jne invalid
    inc r8
    ret
hexnum:
    mov rdx,r12
    sub rdx,r8
    cmp rdx,rcx
    jne invalid
    xor eax,eax
hexloop:
    movzx edx,byte ptr [r8]
    inc r8
    sub edx,48
    cmp edx,9
    jbe hex_digit
    sub dl,17
    and dl,0xdf
    cmp edx,5
    ja invalid
    add edx,10
hex_digit:
    shl rax,4
    or rax,rdx
    dec ecx
    jnz hexloop
    ret
emit_bytes:
    lea edx,[rcx+rcx*2]
    sub ebp,edx
    jb limit
    cmp byte ptr [rbx+139281],0
    jne emit_binary
    lea rsi,[rip+digits]
emit_loop:
    movzx edx,al
    shr edx,4
    mov dl,[rsi+rdx]
    mov [r14],dl
    mov edx,eax
    and edx,15
    mov dl,[rsi+rdx]
    mov [r14+1],dl
    mov byte ptr [r14+2],32
    add r14,3
    shr rax,8
    dec ecx
    jnz emit_loop
    ret
emit_binary:
    lea edx,[rcx+247]
    mov [r14],dl
    inc r14
emit_binary_loop:
    mov [r14],al
    inc r14
    shr rax,8
    dec ecx
    jnz emit_binary_loop
    ret
comment:
    cmp r12,r13
    je output
    cmp byte ptr [r12],10
    lea r12,[r12+1]
    jne comment
    jmp next
emit:
    call emit_bytes
    jmp next
output:
    mov rsi,[rbx+139296]
    mov rdx,r14
    sub rdx,rsi
    cmp byte ptr [rbx+139281],0
    je write_more
    # Swap the buffers. The old input is now dead.
    mov rax,[rbx+139288]
    mov [rbx+139296],rax
    mov [rbx+139288],rsi
    mov r12,r14
    dec byte ptr [rbx+139280]
    jmp dispatch
numeric_start:
    mov rbp,rbx
    mov r13,[rbx+139288]
    cmp byte ptr [rbp+139281],0
    je numeric_setup
    lea rax,[r13+65536]
    cmp rax,[rbp+139312]
    jne numeric_setup
    mov rsi,r13
    mov rdx,r12
    sub rdx,rsi
    jmp write_more
numeric_setup:
    mov r14,[rbx+139296]
    lea r15,[rbx+131088]
    mov rdi,r15
    mov eax,-1
    mov ecx,256
    rep stosd
n0_parse_start:
    xor r10d,r10d
n0_pass_start:
    mov rbx,r13
    xor r9d,r9d
    cmp byte ptr [rbp+139281],0
    je n0_next
    mov [rbp+139320],r13
    lea rbx,[r13+65536]
n0_next:
    cmp byte ptr [rbp+139281],0
    jne b0_token
    cmp rbx,r12
    je n0_pass_end
    mov al,[rbx]
    inc rbx
    cmp al,35
    je n0_comment
    cmp al,32
    je n0_next
    cmp al,9
    jb invalid
    cmp al,13
    jbe n0_next
b0_dispatch:
    cmp al,64
    je n0_define
    cmp al,37
    je n0_rel32
    cmp al,33
    je n0_rel8
    cmp al,38
    je n0_abs32
    cmp al,94
    je n0_arm_b
    cmp al,126
    je n0_arm_bl
    cmp al,71
    jb n0_raw_byte
    cmp al,84
    jbe n0_arm_cond
n0_raw_byte:
    dec rbx
    call n0_pair
    cmp r9d,65536
    jae limit
    mov [r14+r9],al
    inc r9d
    jmp n0_next
b0_token:
    cmp rbx,[rbp+139312]
    je b0_end
    sub rbx,4
    movzx edx,word ptr [rbx]
    test r10d,r10d
    jnz b0_skip_gap
    call b0_gap
b0_skip_gap:
    mov r9d,edx
    mov al,[rbx+3]
    jmp b0_dispatch
b0_end:
    mov edx,[rbp+139308]
    test r10d,r10d
    jnz b0_final
    call b0_gap
b0_final:
    mov r9d,edx
    jmp n0_pass_end
b0_gap:
    mov ecx,edx
    sub ecx,r9d
    jz b0_position
    mov rsi,[rbp+139320]
    lea rdi,[r14+r9]
    rep movsb
    mov [rbp+139320],rsi
b0_position:
    ret
n0_comment:
    cmp rbx,r12
    je n0_pass_end
    cmp byte ptr [rbx],10
    lea rbx,[rbx+1]
    jne n0_comment
    jmp n0_next
n0_define:
    call n0_pair
    test r10d,r10d
    jnz n0_next
    cmp dword ptr [r15+rax*4],-1
    jne invalid
    mov [r15+rax*4],r9d
    jmp n0_next
n0_rel32:
    mov r8d,4
    jmp n0_reference
n0_rel8:
    mov r8d,1
    jmp n0_reference
n0_abs32:
    mov r8d,4
    jmp n0_absolute
n0_arm_cond:
    movzx r11d,al
    sub r11d,71
    or r11d,0x54000000
    jmp n0_arm_branch
n0_arm_b:
    mov r11d,0x14000000
    jmp n0_arm_branch
n0_arm_bl:
    mov r11d,0x94000000
n0_arm_branch:
    mov r8d,4
    test r9b,3
    jnz invalid
    call n0_pair
    test r10d,r10d
    jz n0_placeholder
    mov eax,[r15+rax*4]
    cmp eax,-1
    je invalid
    test al,3
    jnz invalid
    sub eax,r9d
    # The 64 KiB n0_output bound is within signed imm26 range.
    sar eax,2
    cmp r11d,0x54000000
    jb n0_arm_imm26
    cmp r11d,0x5400000d
    ja n0_arm_imm26
    # 64 KiB image bound also fits signed imm19.
    and eax,0x7ffff
    shl eax,5
    jmp n0_arm_combine
n0_arm_imm26:
    and eax,0x03ffffff
n0_arm_combine:
    or eax,r11d
    jmp n0_emit_reference
n0_reference:
    call n0_pair
    test r10d,r10d
    jz n0_placeholder
    mov eax,[r15+rax*4]
    cmp eax,-1
    je invalid
    sub eax,r9d
    sub eax,r8d
    cmp r8d,1
    jne n0_emit_reference
    cmp eax,-128
    jl invalid
    cmp eax,127
    jg invalid
    jmp n0_emit_reference
n0_absolute:
    call n0_pair
    test r10d,r10d
    jz n0_placeholder
    mov eax,[r15+rax*4]
    cmp eax,-1
    je invalid
    jmp n0_emit_reference
n0_placeholder:
    xor eax,eax
n0_emit_reference:
    lea edx,[r9+r8]
    cmp edx,65536
    ja limit
    cmp r8d,1
    je n0_emit_one
    mov [r14+r9],eax
    jmp n0_advance
n0_emit_one:
    mov [r14+r9],al
n0_advance:
    mov r9d,edx
    jmp n0_next
n0_pass_end:
    test r10d,r10d
    jnz n0_output
    inc r10d
    jmp n0_pass_start
n0_output:
    mov rsi,r14
    mov edx,r9d
    jmp write_more
n0_pair:
    cmp byte ptr [rbp+139281],0
    jne b0_pair
    lea rdx,[rbx+2]
    cmp rdx,r12
    ja invalid
    movzx eax,byte ptr [rbx]
    call n0_nibble
    mov ecx,eax
    movzx eax,byte ptr [rbx+1]
    call n0_nibble
    shl ecx,4
    or eax,ecx
    add rbx,2
    ret
b0_pair:
    movzx eax,byte ptr [rbx+2]
    ret
n0_nibble:
    cmp eax,48
    jb invalid
    cmp eax,57
    ja n0_letter
    sub eax,48
    ret
n0_letter:
    or eax,32
    sub eax,97
    cmp eax,5
    ja invalid
    add eax,10
    ret
write_more:
    test rdx,rdx
    jz success
    mov edi,1
    mov eax,edi
    syscall
    cmp eax,-4
    je write_more
    test eax,eax
    jle io_error
    add rsi,rax
    sub rdx,rax
    jmp write_more
success:
    xor edi,edi
    jmp finish
io_error:
    mov edi,1
    jmp finish
invalid:
    mov edi,2
    jmp finish
limit:
    mov edi,3
finish:
    xor eax,eax
    mov al,60
    syscall
n1_table:
    .byte 19,0
    .ascii "ret"
    .byte 0xc3
    .byte 19,0
    .ascii "nop"
    .byte 0x90
    .byte 39,0
    .ascii "syscall"
    .byte 0x0f,0x05
    .byte 35,0
    .ascii "ud2"
    .byte 0x0f,0x0b
    .byte 20,0
    .ascii "int3"
    .byte 0xcc
    .byte 20,37
    .ascii "jmp:"
    .byte 0xe9
    .byte 21,37
    .ascii "call:"
    .byte 0xe8
    .byte 35,37
    .ascii "je:"
    .byte 0x0f,0x84
    .byte 36,37
    .ascii "jne:"
    .byte 0x0f,0x85
    .byte 21,33
    .ascii "jmp8:"
    .byte 0xeb
    .byte 20,33
    .ascii "je8:"
    .byte 0x74
    .byte 21,33
    .ascii "jne8:"
    .byte 0x75
    .byte 71,0
    .ascii "a64.ret"
    .byte 0xc0,0x03,0x5f,0xd6
    .byte 71,0
    .ascii "a64.nop"
    .byte 0x1f,0x20,0x03,0xd5
    .byte 72,0
    .ascii "a64.svc0"
    .byte 0x01,0x00,0x00,0xd4
    .byte 6,94
    .ascii "a64.b:"
    .byte 7,126
    .ascii "a64.bl:"
    .byte 9,71
    .ascii "a64.b.eq:"
    .byte 9,72
    .ascii "a64.b.ne:"
    .byte 9,73
    .ascii "a64.b.hs:"
    .byte 9,74
    .ascii "a64.b.lo:"
    .byte 9,75
    .ascii "a64.b.mi:"
    .byte 9,76
    .ascii "a64.b.pl:"
    .byte 9,77
    .ascii "a64.b.vs:"
    .byte 9,78
    .ascii "a64.b.vc:"
    .byte 9,79
    .ascii "a64.b.hi:"
    .byte 9,80
    .ascii "a64.b.ls:"
    .byte 9,81
    .ascii "a64.b.ge:"
    .byte 9,82
    .ascii "a64.b.lt:"
    .byte 9,83
    .ascii "a64.b.gt:"
    .byte 9,84
    .ascii "a64.b.le:"
    .byte 35,37
    .ascii "jb:"
    .byte 0x0f,0x82
    .byte 36,37
    .ascii "jae:"
    .byte 0x0f,0x83
    .byte 36,37
    .ascii "jbe:"
    .byte 0x0f,0x86
    .byte 35,37
    .ascii "ja:"
    .byte 0x0f,0x87
    .byte 35,37
    .ascii "jl:"
    .byte 0x0f,0x8c
    .byte 36,37
    .ascii "jge:"
    .byte 0x0f,0x8d
    .byte 36,37
    .ascii "jle:"
    .byte 0x0f,0x8e
    .byte 35,37
    .ascii "jg:"
    .byte 0x0f,0x8f
    .byte 1,64
    .ascii ":"
    .byte 1,37
    .ascii "%"
    .byte 1,33
    .ascii "!"
    .byte 1,38
    .ascii "&"
    .byte 0
.macro op key, kind, opcode
    .byte 1f-0f,\kind
    .long \opcode
0:  .ascii "\key"
1:
.endm
n2_ops:
    op "x64.mov:",1,0x89
    op "x64.add:",1,0x01
    op "x64.sub:",1,0x29
    op "x64.xor:",1,0x31
    op "x64.and:",1,0x21
    op "x64.or:",1,0x09
    op "x64.cmp:",1,0x39
    op "x64.movi:",2,0
    op "a64.add:",3,0x8b000000
    op "a64.sub:",3,0xcb000000
    op "a64.xor:",3,0xca000000
    op "a64.and:",3,0x8a000000
    op "a64.or:",3,0xaa000000
    op "a64.movi:",4,0xd2800000
    op "a64.addi:",5,0x91000000
    op "a64.subi:",5,0xd1000000
    op "a64.cmp:",6,0xeb00001f
    op "a64.cmpi:",7,0xf100001f
    .byte 0
digits: .ascii "0123456789abcdef"
end:
