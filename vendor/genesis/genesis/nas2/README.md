# NAS2 / Genesis G1c — native operand encoding

Native x86-64 Linux, 1443-byte ELF. NAS2 -> NAS1 -> NAS0 -> flat machine image.
The initial machine image is materialized by G0; subsequent builds need no external
assembler, linker or compiler. The readable .S audit source is not required by the bootstrap.

## Operand subset (64-bit integers only)

Whitespace separates tokens; no spaces inside operands. Registers are canonical decimal.
x64 r0..r15 map to RAX, RCX, RDX, RBX, RSP, RBP, RSI, RDI, R8..R15.
AArch64 x0..x30 are architectural registers; x31 (SP/ZR ambiguity) is excluded.
Immediate literals are fixed-width hexadecimal, case insensitive, without 0x.

| Syntax | Encoding |
|---|---|
| x64.mov:rD,rS | MOV r64,r64 |
| x64.add / sub / xor / and / or / cmp:rD,rS | REX.W + opcode + ModRM |
| x64.movi:rD,0123456789abcdef | MOVABS r64,imm64 (16 hex digits) |
| a64.add / sub / xor / and / or:xD,xN,xM | ADD/SUB/EOR/AND/ORR shifted register, shift 0 |
| a64.cmp:xN,xM / a64.cmpi:xN,fff | CMP register / imm12, updates NZCV |
| a64.movi:xD,1234 | MOVZ imm16, shift 0 (4 digits) |
| a64.addi / subi:xD,xN,fff | ADD/SUB immediate (3 digits, shift 0) |

Other tokens are forwarded to NAS1 (including labels, fixed mnemonics and raw
bytes); comments stripped. NAS2 rejects malformed supported operands; downstream
NAS1/NAS0 reject unsupported tokens and invalid labels. Stop at any nonzero exit.
This is not a full assembler, ABI validator, or instruction safety checker.

Native input and output buffers each 64 KiB, explicit stack reservation
131104 bytes plus at most 16 bytes temporary pushes/return addresses.
No heap or recursion. Exit 0 success, 1 I/O error (default SIGPIPE may
terminate), 2 invalid operand, 3 capacity overflow. No stdout on syntax/limit error.

## Bootstrap

```sh
./seed < genesis/nas2/x86_64-linux.hex > nas2
chmod +x nas2
./nas2 < genesis/nas2/x86_64-linux.nas2 > self.nas1 &&
./nas1 < self.nas1 > self.nas0 &&
./nas0 < self.nas0 > nas2-next &&
cmp nas2 nas2-next
```

Canonical NAS2 source uses 83 symbolic relocations and 38 register operations;
remaining instructions, data and headers still include raw bytes.
Independent local oracle checks: 1856 x86-64 encodings and 5084 AArch64 encodings.
The AArch64 output is cross-encoding, not a native AArch64 host yet.
SHA-256: 62e23b0ed5bc719b704bd56d0c7641f2d4b413750c516820dccc2b0ebbb8c448.

Subsequent stages: [NAS3 memory operands](../nas3/README.md) and [Crystal ELF/PE writer](https://github.com/LuwnFM/Niron-SDO/tree/main/crystal/formats). AArch64 B/BL/B.cond are supported by NAS0/NAS1; still pending: Windows/AArch64 native assembler hosts, Core frontend. G1 is not complete.
