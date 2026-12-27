# Apache-2.0. Linux RV64I LP64. Define RVC=1 for the optional RV64IC profile.
# No relaxation, FPU or libc.
.ifdef RVC
.option rvc
.else
.option norvc
.endif
.option norelax
.text
.globl image
image:
.byte 127,69,76,70,2,1,1,0
.zero 8
.short 2,243
.word 1
.quad entry,64,0
.ifdef RVC
.word 1                      # EF_RISCV_RVC
.else
.word 0
.endif
.short 64,56,1,0,0,0
.word 1,5
.quad 0,0x400000,0x400000,end-image,end-image,4096
entry:
    addi sp,sp,-16
    li s0,1                  # leading 1 marks the pair boundary
    mv a1,sp                 # one-byte buffer
    li a2,1
    li s2,-4                 # -EINTR
    li t0,5                  # whitespace offsets <5, letter offsets <=5
    li t1,63                 # read syscall number
newline:
    li s1,0                  # comment flag, pending survives LF
read:
    mv a7,t1
io:
    addi a0,a7,-63           # fd 0 read, fd 1 write
    ecall
    beq a0,s2,io
    bne a0,a2,short
    bne a7,t1,read           # write completed
    lbu a3,0(sp)
    li a5,10
    beq a3,a5,newline
    bnez s1,read
    addi a4,a3,-35           # hash begins comment
    seqz s1,a4
    bnez s1,read
    addi a4,a4,3             # original byte minus 32
    beqz a4,read
    addi a4,a4,23            # original byte minus 9
    bltu a4,t0,read
    addi a4,a3,-48
    bltu a4,a5,digit
    andi a4,a4,-33           # clear bit 5 of byte-48, fold 49..54 onto 17..22
    addi a4,a4,-17
    bltu t0,a4,invalid
    addi a4,a4,10
digit:
    slli s0,s0,4
    or s0,s0,a4              # 1 -> 0x1H -> 0x1HL
    bltu s0,t1,read          # pending 16..31 < 63, complete 256..511
    sb s0,0(sp)              # low byte is the complete pair
    li s0,1
    addi a7,a7,1             # read (63) to write (64)
    j io
short:
    bnez a0,error
    addi a0,a7,-63           # zero read is EOF, zero write is error
    beq s0,a2,finish
invalid:
    li a0,2
    j finish
error:
    li a0,1
finish:
    li a7,93
    ecall
end:
