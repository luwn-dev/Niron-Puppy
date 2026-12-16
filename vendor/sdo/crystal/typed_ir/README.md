# Closed typed IR — version 1 (NIR1)

Native Linux x64 checker/folder, 567-byte ELF; SHA-256
`1f2ce338de370bc5fc9d9e44d6ee4b3dd90e15246ab3b9eac20e1e6f4c129264`.
Canonical HEX/NAS0 (39 relative fixups), independent assembler audit.
36864-byte fixed frame, no calls, no heap, no recursion. This wire
contract is an experimental first slice toward unified typed IR, not
a change to D0/D1 or Core V/T protocols.

Header: 8 B, ASCII NIR1 followed by four zero reserved bytes. Target
independent. Each record: 1 B opcode, 1 B type (1 = u64 only), 8 B
little-endian unsigned payload. Exact EOF after the single return.

| Op | Payload | Semantics |
|---:|---|---|
| 1 | literal | push u64 |
| 2 | zero | pop RHS and add to LHS, modulo 2^64 |
| 3 | zero | pop RHS and subtract from LHS, modulo 2^64 |
| 4 | next local ordinal | bind sole stack value, clear stack |
| 5 | previously bound ordinal | push local value |
| 0 | zero | return sole stack value, exact EOF |

Inputs <=32768 bytes, max stack depth 64 and 64 initialized locals.
Every record must have type 1, exact length, valid opcode and argument.
Reject unknown type/version/reserved data, underflow, invalid depth,
duplicate/skipped binding, unknown load, missing/truncated/early return
and trailing bytes. Status 0/1/2/3 = success/I/O/invalid/limit.
No emission before complete verification. The checker uses two independent
64-slot tables and computes the closed pure result modulo 2^64. It emits
19 bytes of existing D1 protocol: selector x/a, LE64 zero spill budget,
constant opcode 1 + LE64 result, end opcode 0. No user pointer or type
metadata survives in machine code. Rejected source or wire does not publish an executable via this pipeline.
This is a tested contract, not a proof of the trusted parser/checker
implementation or arbitrary machine code.

This folding strategy is sound for the closed effect-free terminating
subset only. General runtime locals, mutable state, branches, calls,
linear/causal resources and target-specific machine IR require additional
versioned contracts; do not extend by assuming all programs are constant.
The fixed input and table bounds describe compiler storage, not OS or
whole executable memory guarantees.

Producer: [typed source frontend](../../frontend/typed/README.md).
Consumer: [D1](../direct_reg/README.md). Independent Python oracle,
G0/NAS0/assembler equivalence and native target pipeline in
`tests/test_typed_frontend.py`. No Python or hosted assembler in the
production offline driver.

The separate [NIR2 checker](../typed_ir_v2/README.md) adds checked remainder and shifts. NIR1 wire compatibility is preserved.
