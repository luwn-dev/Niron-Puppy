/* U1 native AArch64 Linux host. Same wire contract as the x64 kernel. */
.text
image:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.hword 2,183
.word 1
.quad 0x400000+entry-image,64,0
.word 0
.hword 64,56,1,0,0,0
.word 1,5
.quad 0,0x400000,0x400000,end-image,end-image,4096
entry:
    sub sp,sp,64
    mov x19,sp
    mov x1,x19
    mov x2,24
    bl read_block
    cbz x0,invalid
    adr x9,magic
    ldr x9,[x9]
    ldr x10,[x19]
    cmp x9,x10
    b.ne invalid
    ldr x20,[x19,8]
    ldr x21,[x19,16]
    cmp x21,1
    b.eq next_row
    cmp x21,2
    b.ne invalid
next_row:
    mov x1,x19
    mov x2,16
    bl read_block
    cbz x0,success
    ldr w9,[x19,4]
    cbnz w9,invalid
    ldrb w9,[x19]
    cmp w9,10
    b.hi invalid
    cbz w9,raw
    cmp w9,2
    b.ls simple
    ldrb w10,[x19,3]
    cbnz w10,invalid
    ldrb w10,[x19,1]
    ldrb w11,[x19,2]
    mov w12,15
    cmp x21,1
    b.eq reg_limit
    mov w12,30
reg_limit:
    cmp w10,w12
    b.hi invalid
    cmp w11,w12
    b.hi invalid
    cmp w9,10
    b.eq immediate
    ldr x12,[x19,8]
    cbnz x12,invalid
    cmp x21,1
    b.ne arm_reg
    sub w9,w9,3
    adr x12,x64_ops
    ldrb w12,[x12,w9,uxtw]
    strb w12,[x19,33]
    lsr w13,w10,3
    lsr w14,w11,3
    orr w13,w13,w14,lsl 2
    mov w14,0x48
    orr w13,w13,w14
    strb w13,[x19,32]
    and w10,w10,7
    and w11,w11,7
    orr w10,w10,w11,lsl 3
    orr w10,w10,0xc0
    strb w10,[x19,34]
    mov x2,3
    b emit
arm_reg:
    sub w12,w9,3
    adr x13,arm_ops
    ldr w12,[x13,w12,uxtw 2]
    orr w12,w12,w11,lsl 16
    cmp w9,3
    b.eq arm_dst
    orr w12,w12,w10,lsl 5
    cmp w9,9
    b.eq arm_word
arm_dst:
    orr w12,w12,w10
arm_word:
    str w12,[x19,32]
    mov x2,4
    b emit
immediate:
    cbnz w11,invalid
    ldr x12,[x19,8]
    cmp x21,1
    b.ne arm_imm
    lsr w13,w10,3
    add w13,w13,0x48
    strb w13,[x19,32]
    and w13,w10,7
    add w13,w13,0xb8
    strb w13,[x19,33]
    stur x12,[x19,34]
    mov x2,10
    b emit
arm_imm:
    mov w13,0xd2800000
    orr w13,w13,w10
    mov w14,0
    add x15,x19,32
arm_imm_loop:
    and w16,w12,0xffff
    orr w16,w13,w16,lsl 5
    str w16,[x15],4
    lsr x12,x12,16
    add w14,w14,1
    cmp w14,4
    b.eq arm_imm_done
    mov w13,0xf2800000
    orr w13,w13,w14,lsl 21
    orr w13,w13,w10
    b arm_imm_loop
arm_imm_done:
    mov x2,16
    b emit
simple:
    ldr w10,[x19]
    cmp w10,w9
    b.ne invalid
    ldr x10,[x19,8]
    cbnz x10,invalid
    cmp x21,1
    b.ne arm_simple
    mov w10,0xc3
    cmp w9,1
    b.eq simple_byte
    mov w10,0x90
simple_byte:
    strb w10,[x19,32]
    mov x2,1
    b emit
arm_simple:
    adr x10,arm_simple_words
    sub w9,w9,1
    ldr w10,[x10,w9,uxtw 2]
    str w10,[x19,32]
    mov x2,4
    b emit
raw:
    ldurh w10,[x19,1]
    cbnz w10,invalid
    ldrb w2,[x19,3]
    cbz w2,invalid
    cmp w2,8
    b.hi invalid
    ldr x12,[x19,8]
    str x12,[x19,32]
    cmp w2,8
    b.eq emit
    lsl w13,w2,3
    lsr x12,x12,x13
    cbnz x12,invalid
emit:
    subs x20,x20,x2
    b.lo limit
    add x1,x19,32
write_block:
    mov x0,1
    mov x8,64
    svc 0
    cmn x0,4
    b.eq write_block
    cmp x0,0
    b.le io_error
    add x1,x1,x0
    subs x2,x2,x0
    b.ne write_block
    b next_row
read_block:
    mov x22,x2
read_loop:
    mov x0,0
    mov x8,63
    svc 0
    cmn x0,4
    b.eq read_loop
    tbnz x0,63,io_error
    cbz x0,read_eof
    add x1,x1,x0
    subs x2,x2,x0
    b.ne read_loop
    mov x0,1
    ret
read_eof:
    cmp x2,x22
    b.ne invalid
    ret
success:
    mov x0,0
    b finish
io_error:
    mov x0,1
    b finish
invalid:
    mov x0,2
    b finish
limit:
    mov x0,3
finish:
    mov x8,93
    svc 0
.balign 8
magic: .ascii "NIRONU1\0"
x64_ops: .byte 0x89,0x01,0x29,0x31,0x21,0x09,0x39
.balign 4
arm_ops: .word 0xaa0003e0,0x8b000000,0xcb000000,0xca000000,0x8a000000,0xaa000000,0xeb00001f
arm_simple_words: .word 0xd65f03c0,0xd503201f
end:
