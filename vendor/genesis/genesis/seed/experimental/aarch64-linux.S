/* Experimental strict ARM64 G0 candidate; external assembler for audit only. */
.text
image:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,183
.word 1
.quad 0x400000 + entry-image, ph-image, 0
.word 0
.short 64,56,1,0,0,0
ph:
.word 1,5
.quad 0,0x400000,0x400000,end-image,end-image,65536
entry:
    sub sp,sp,#16
    mov w19,#-1
reset_comment:
    mov w20,#0
read_byte:
    mov x0,#0
    mov x1,sp
    mov x2,#1
    mov x8,#63
    svc #0
    cmn x0,#4
    b.eq read_byte
    cmp x0,#0
    b.lt io_error
    b.eq eof
    ldrb w9,[sp]
    cmp w9,#10
    b.eq reset_comment
    cbnz w20,read_byte
    cmp w9,#35
    b.eq comment
    cmp w9,#32
    b.eq read_byte
    sub w10,w9,#9
    cmp w10,#4
    b.ls read_byte
    sub w10,w9,#48
    cmp w10,#9
    b.ls nibble
    orr w9,w9,#32
    sub w10,w9,#97
    cmp w10,#5
    b.hi invalid
    add w10,w10,#10
nibble:
    tbz w19,#31,low
    mov w19,w10
    b read_byte
low:
    orr w10,w10,w19,lsl #4
    strb w10,[sp]
    mov w19,#-1
write_byte:
    mov x0,#1
    mov x1,sp
    mov x2,#1
    mov x8,#64
    svc #0
    cmn x0,#4
    b.eq write_byte
    cmp x0,#1
    b.ne io_error
    b read_byte
eof:
    tbnz w19,#31,finish
invalid:
    mov x0,#2
finish:
    mov x8,#93
    svc #0
comment:
    mov w20,#1
    b read_byte
io_error:
    mov x0,#1
    b finish
end:

