// Apache-2.0. Linux AArch64. Standard ELF64 headers and one RX load.
.text
image:
.byte 127,69,76,70,2,1,1,0
.zero 8
.short 2,183
.word 1
.quad 0x400000+entry-image,64,0
.word 0
.short 64,56,1,0,0,0
.word 1,5
.quad 0,0x400000,0x400000,end-image,end-image,65536
entry:
    sub sp,sp,#16
    mov x1,sp
    mov x2,#1
    mov w20,wzr                 // initially outside a comment
reset:
    mov w19,#1                  // leading 1 marks the pair boundary
read:
    mov w8,#63
io:
    sub w0,w8,#63               // read=63 on fd 0, write=64 on fd 1
    svc #0
    cmn x0,#4
    b.eq io                     // EINTR, same operation and byte
    cmp x0,#1
    b.eq success
    sub w0,w8,#63               // zero read: 0, zero write: 1
    csel w0,w2,w0,hi            // unsigned above 1 includes negative errno
    cbnz w0,finish
    tbz w19,#4,finish           // EOF: bit 4 marks an unpaired digit
invalid:
    mov w0,#2
finish:
    mov w8,#93
    svc #0
success:
    tbz w8,#0,reset              // of 63 and 64, only write is even
    ldrb w9,[sp]
    cmp w9,#10
    csel w20,wzr,w20,eq         // LF clears comment, then skips as whitespace
    cmp w9,#35
    csel w20,w2,w20,eq
    cbnz w20,read
    sub w10,w9,#9
    cmp w9,#32
    ccmp w10,#4,#4,ne           // space sets Z, else unsigned 09..0d
    b.ls read
    sub w10,w9,#48
    cmp w10,#9
    b.ls digit
    orr w9,w9,#32               // ASCII letters to lowercase
    sub w10,w9,#97
    cmp w10,#5
    b.hi invalid
    add w10,w10,#10
digit:
    orr w19,w10,w19,lsl #4      // 1 -> 0x1H -> 0x1HL
    tbz w19,#8,read
    strb w19,[sp]               // drop marker, emit HL
    mov w8,#64
    b io
end:
