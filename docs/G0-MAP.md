# G0 byte map for Linux x86-64

Offsets are hexadecimal. Each row begins at its offset and ends before the next.
Run `python3 tests/g0-layout.py` to verify every byte. The original HEX stays machine-readable.

The input accepts ASCII hex in either case. Space and 09–0d are ignored.
A hash starts a comment through LF or EOF. Pairs can span comments.
Status 0 means complete pairs, 1 means an I/O failure, 2 means invalid input
or a dangling digit. Already written bytes remain visible. A closed pipe can
terminate G0 via SIGPIPE. Ignoring SIGPIPE makes that write return EPIPE.
Publish output only after success. This fixed-address executable assumes
the Linux syscall ABI and a writable initial stack. Tests do not constitute a formal proof.

| Offset | Bytes | Meaning |
| --- | --- | --- |
| 0x00 | 7f 45 4c 46 | ELF magic |
| 0x04 | 02 01 01 00 | ELF64, little endian, version 1, System V |
| 0x08 | 00 00 00 00 00 00 00 00 | ABI version and padding |
| 0x10 | 02 00 3e 00 | ET_EXEC and EM_X86_64 |
| 0x14 | 01 00 00 00 | ELF version |
| 0x18 | 78 00 40 00 00 00 00 00 | Entry 0x400078, just past both headers |
| 0x20 | 40 00 00 00 00 00 00 00 | Program header offset 64 |
| 0x28 | 00 00 00 00 00 00 00 00 | No section table |
| 0x30 | 00 00 00 00 | No processor flags |
| 0x34 | 40 00 38 00 01 00 | Header 64, program entry 56, one entry |
| 0x3a | 00 00 00 00 00 00 | No section headers or string index |
| 0x40 | 01 00 00 00 | PT_LOAD |
| 0x44 | 05 00 00 00 | Read and execute |
| 0x48 | 00 00 00 00 00 00 00 00 | Segment starts at file offset zero |
| 0x50 | 00 00 40 00 00 00 00 00 | Virtual address 0x400000 |
| 0x58 | 00 00 40 00 00 00 00 00 | Physical address field mirrors virtual address |
| 0x60 | dc 00 00 00 00 00 00 00 | File size 220 |
| 0x68 | dc 00 00 00 00 00 00 00 | Memory size 220 |
| 0x70 | 00 10 00 00 00 00 00 00 | Alignment 4096 |
| 0x78 | 6a 01 54 5e 5a | Push 1 and its stack address, pop RSI = initial RSP minus 8 and RDX = 1. RSP restored. One byte in the red zone |
| 0x7d | b3 ff | BL = ff means no pending high digit |
| 0x7f | 31 ed | Clear EBP comment flag on entry or LF. Keep pending digit |
| 0x81 | 31 ff | EDI = 0 selects stdin |
| 0x83 | 89 f8 0f 05 | EAX = EDI selects read(0) or write(1). Syscall clobbers RCX and R11 |
| 0x87 | 83 f8 fc 74 f7 | Retry -EINTR with same arguments |
| 0x8c | 39 d0 74 0f 77 06 | One byte succeeded. Unsigned above one includes other negative errors |
| 0x92 | 84 db 78 04 | Signed BL detects ff. EOF with no pending digit exits 0. Zero write exits 1 because EDI is still 1 |
| 0x96 | ff c2 | Pending digit at EOF or invalid input increments EDX to 2 |
| 0x98 | 89 d7 | Copy error code to EDI |
| 0x9a | 6a 3c 58 0f 05 | Push/pop loads exit number 60. The scratch byte is dead |
| 0x9f | 85 ff 75 de | A successful write returns to reading |
| 0xa3 | 8a 06 3c 0a 74 d6 | Load byte. LF ends comment |
| 0xa9 | 3c 23 0f 44 ea 85 ed 75 cf | Hash sets EBP to one via conditional move. While set skip bytes |
| 0xb2 | 3c 20 74 cb | Skip ASCII space |
| 0xb6 | 2c 09 3c 04 76 c5 | Subtract 9 modulo 256. Unsigned 0 through 4 covers HT through CR |
| 0xbc | 2c 27 3c 09 76 0a | Subtract 39 more to map ASCII digits to 0 through 9 |
| 0xc2 | 2c 11 24 df 3c 05 77 cc | Subtract 17 to align A with zero. Clear bit 5 for case folding. Reject above 5 |
| 0xca | 04 0a | Add 10 for A through F |
| 0xcc | 93 | Swap digit into BL and old state into AL. Upper bits of EBX are irrelevant |
| 0xcd | c0 e0 04 72 af | Shift AL left four. Carry is old bit 4, set only for ff. First digit waits |
| 0xd2 | 08 d8 88 06 | Combine high and low digits and store through RSI |
| 0xd6 | b3 ff 89 d7 eb a7 | Reset BL, set EDI to one and reuse syscall path |
