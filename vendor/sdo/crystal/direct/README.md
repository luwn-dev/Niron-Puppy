# Crystal Direct D0 — typed binary IR to native instructions

Native x86-64 Linux host, 753-byte ELF. SHA-256:
520a23cc81740f44fea5d39cde729d2fae0e06b500fb2b96a3ce0cb159e965e4.

D0 is the first restricted direct machine-code lowering, not a Niron source
parser or the full SDO compiler. G0/NAS0 reproduce its native image from
the canonical .nas0 file (43 relative fixups, including RIP-relative data).
The .S file is an independent audit source. Normal compilation of D0
binary IR uses neither NAS nor an external assembler or linker.

## Binary protocol, little endian

Header: u8 ISA selector (ASCII x for x86-64, a for AArch64) and u64
maximum explicit operand-stack bytes. Then:

| Opcode | Stack effect | Meaning |
|---|---|---|
| 01 + u64 | -> u64 | constant |
| 02 | u64,u64 -> u64 | add |
| 03 | u64,u64 -> u64 | subtract |
| 04 | u64,u64 -> u64 | xor |
| 05 | u64,u64 -> u64 | and |
| 06 | u64,u64 -> u64 | or |
| 00 | u64 -> return | end; exact EOF required |

All values are unsigned 64-bit integers; arithmetic wraps modulo 2^64.
The top operand is RHS, the next is LHS. Each binary operation consumes
two values and produces one; no arbitrary registers, pointers, user
memory accesses, calls, effects, loops or control flow in D0. The return
requires exactly one value. The serialized evaluation order is an
execution witness, not a global SDO tick or general causal graph.

The generator validates underflow, final depth, stack budget, exact
record lengths, unknown opcodes and trailing bytes. AArch64 operand
slots are 16 bytes (SP remains aligned), x86-64 slots 8 bytes. The
budget covers only those explicit generated stack slots, not the
caller's frame, entry stub, OS guard pages or return address. The
generated leaf uses only volatile registers and restores the original
SP before returning its u64 in RAX/X0. AArch64 constants are constructed
with MOVZ/MOVK; x86-64 with MOVABS. Arithmetic instructions use
compact encoding tables, not a textual assembler. No dynamic allocation.
There is no optimizer yet; pushes/pops and full-width immediate encodings
are deliberately simple and auditable.

The native generator uses a 65536-byte stack frame plus one 8-byte
return address, no heap. Output is bounded to 65500 bytes for the
existing Crystal Flat writer. It stages the entire output in memory;
syntax/budget/capacity errors emit no code. Return 0 success, 1 I/O
error (SIGPIPE may terminate), 2 invalid IR, 3 stack/output capacity.
An I/O error can leave partial output. This fixed output buffer is a D0
implementation limit, not a language limit.

## Compile example without NAS

After materializing the direct emitter and Crystal Flat via G0, supply
binary IR to the emitter and prepend the flat packer's target selector.
The example file is an inspectable hexadecimal serialization; production
frontends will emit binary directly. The following demonstration uses
G0 only to decode the example's hex representation, not as an assembler:

```sh
./seed < examples/direct42-x64.ir.hex > expression.ir
./direct < expression.ir > expression.bin &&
(printf x; cat expression.bin) | ./crystal-pack > app
chmod +x app
./app
echo $?
```

The same x86-64 payload can be wrapped with selector w for Windows;
AArch64 uses the a selector in both IR header and packer. The packer
still has the fixed-image and unwind limitations documented in its own
README. Test-only Python and external assemblers independently audit
the native image and instruction bytes.

## Manifest boundary

D0 validates a closed, effect-free integer subset and emits all machine
operations from that same validated stream. No arbitrary machine code
is accepted as IR. It does not consume V0 region certificates, certify
source-to-IR lowering, implement path-sensitive typestate, prove entire
application memory budgets, optimize SEC or support 5D/7D/8D yet.
The mandatory semantic checks must precede general Crystal emission.
NAS remains the bootstrap/audit path; no claim that the complete compiler
is self-hosted. Next: typed SSA/region IR with verified lowering, shared
binary ISA encoding, register allocation and checked relocations.
