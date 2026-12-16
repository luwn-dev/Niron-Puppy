# NAS3 / Genesis G1d.2 — memory operands

Native Linux x86-64 lowering stage, 1213-byte ELF. NAS3 -> NAS2 -> NAS1 -> NAS0.
No dynamic allocation or recursion. Input/output buffers each 64 KiB, stack
reservation 131104 bytes plus at most 16 bytes for one temporary value and
return address. Exit codes 0 success, 1 I/O error (default SIGPIPE may
terminate), 2 invalid operand, 3 capacity overflow. No stdout on syntax/limit
error. Unknown tokens are forwarded to NAS2; use the complete pipeline.

| Syntax | Encoding |
|---|---|
| x64.ld:rD,rB,dddddddd | MOV r64,[base+signed disp32] |
| x64.st:rS,rB,dddddddd | MOV [base+signed disp32],r64 |
| a64.ld:xD,xB,dddd | LDR or LDUR xD,[base+byte offset] |
| a64.st:xS,xB,dddd | STR or STUR xS,[base+byte offset] |

x64 register mapping identical to NAS2, all 16 data/base registers. The signed
displacement is represented as eight hexadecimal digits in two's complement;
always emitted as disp32, including SIB for RSP/R12. AArch64 data register
x0..x30, base x0..x30 or literal sp. Offset is four hex digits, signed two's-complement 16-bit. Prefer scaled unsigned imm12 for nonnegative multiples of eight up to 32760; otherwise use signed unscaled imm9 for -256..255. Reject other values. `a64.spsub:hhh` / `a64.spadd:hhh` adjust SP by an unsigned three-digit hex immediate, divisible by 16 (0..4080). No index addressing,
writeback, other widths or ARM32 yet. This is machine encoding, NOT a proof
of memory bounds, ownership or instruction safety; those belong to 4D/6D.

Example: examples/memory42-x64.nas3 reserves an eight-byte stack slot,
stores 42, clears the register, loads 42 and returns. ARM64 uses a 32-byte aligned frame, saves/restores LR, calls a helper via BL and uses negative offsets to a base inside the frame. The Crystal packer creates the native executable.

Canonical symbolic source uses 86 named control-flow relocations. The
machine image can be reproduced through G0/NAS3/NAS2/NAS1/NAS0; GNU as is
only the independent development/audit oracle. SHA-256:
64dd7ffdf84421f49457d71fa3fe7f565dc838ab6280c41d17507a18c4ea05af.

Tests: 2560 x86-64 and 26304 AArch64 encodings (including 512 SP adjustments) independently compared with
GNU as and Clang; malformed operands and buffer limits. Cross-target programs
are built in Linux CI and executed on native Windows and Linux ARM64 runners.
