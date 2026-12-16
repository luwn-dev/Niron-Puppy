# Closed typed IR — version 2 (NIR2)

Separate native Linux x64 checker/folder, 681-byte ELF; SHA-256
`f76f300019be52289cd8edcd0ffcccd77bac759073c5ec4da0f6276b69304260`.
Canonical HEX/NAS0 (49 relative fixups), independent assembler audit.
36864-byte fixed frame, no calls, no heap, no recursion. Retains the
[NIR1](../typed_ir/README.md) record layout, bounds, statuses and existing
operations, but header is ASCII NIR2 followed by four zero reserved bytes.
NIR1 and NIR2 checkers reject each other's headers. Existing D1 contract unchanged.

| Added opcode | Payload | Semantics |
|---:|---|---|
| 6 | zero | unsigned remainder; RHS strictly nonzero |
| 7 | zero | shift left modulo 2^64; RHS 0..63 |
| 8 | zero | logical shift right; RHS 0..63 |

All operators consume two u64 operands and produce one. Invalid type,
underflow, nonzero reserved payload, zero divisor or out-of-range shift
are rejected with status 2. No partial D1 output on arithmetic rejection.
Capacity errors status 3, I/O errors status 1. The native implementation
validates divisor before DIV and checks shift count before SHL/SHR;
no dependence on hardware count masking or divide traps. Closed pure
computation folds to the same 19-byte D1 protocol as NIR1.

The future general language must prove these arithmetic preconditions or
express a checked operation as an explicit typed failure path whose
resource obligations are verified. No panic/unwind semantics in this seed.
No general runtime-variable backend, ownership proof or integrated SDO
compiler yet. [Producer](../../frontend/typed_v2/README.md).
