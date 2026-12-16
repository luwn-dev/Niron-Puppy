# Crystal Direct D1 — register-cached binary lowering

Native Linux x86-64 host; 1040-byte ELF. SHA-256:
2fb1c009b30d6b23fe93cf0982e0f47b861be07001c1755452530809f2ebb1e6.
G0/NAS0 reproduce its canonical .nas0 image with 72 symbolic fixups.
The .S is an independent audit source. D0 is retained for comparison.

Same binary operation format and modular u64 arithmetic as [D0](../direct/README.md).
The budget field continues to bound **actual explicit operand stack bytes**,
not logical operand depth; therefore D1 accepts some programs rejected by D0.
First three logical stack slots are held in RAX, RCX, RDX or X0, X1, X2.
All deeper slots use a physical LIFO spill stack. Scratch registers R8/R9
or X3/X4 operate on spilled values. After each instruction the cache and
spill stack represent the exact abstract stack. Each binary operation
consumes RHS and LHS in that order; result replaces LHS. The leaf returns
with original SP and result in RAX/X0. Registers used are volatile on
all three supported target ABIs. ARM64 maintains 16-byte SP alignment.
No runtime heap, external effects or arbitrary memory accesses.

For peak logical depth d, peak explicit operand-stack bytes =
max(0,d-3)*slot, slot=8 on x64 or 16 on ARM64. Budget checked before
emitting each constant. The budget excludes the caller, return address,
entry stub and OS stack requirements; callers must separately account for
those. Zero budget is valid if depth never exceeds three.
x64 constants fitting u32 use zero-extending MOV r32,imm32; otherwise MOVABS.
ARM64 emits MOVZ for the first chunk and MOVK only for nonzero higher chunks.
Direct encoder computes register instruction fields; no NAS at ordinary
compilation time. Allocation is a simple fixed three-slot cache, not
general SSA linear scan. All operands remain single-consumption values.
No reordering, SEC/CSE or constant folding yet.

Native compiler working frame is 65536 bytes plus at most 16 bytes for
call/emit temporary (tail jumps in push/pop helpers). Output limit 65500
bytes; exact EOF checked before emitting any code. Exit codes and
transaction semantics are D0-compatible. D1 is not the full Core compiler
or proof of arbitrary machine code. It does not integrate V0 region
certificates, CFG joins, user memory operations or the full SDO laws.

## Measurements

For 19+23, D0 emits 30 bytes (x64) / 64 bytes (ARM64), D1 emits
14 / 16 bytes, with zero explicit operand-stack bytes instead of 16 / 32.
These are measured code sizes, not a measured runtime speedup.
The host emitter grows from 753 to 1040 bytes. D0 and D1 remain separate
for regression checks; a production D1-only pipeline need not include D0.

Tests: 255 programs per ISA against independent GNU as / Clang,
full u64 execution on x64, actual spill budget boundaries and malformed
IR, exact output limit, deterministic native ELF/PE generation.
Native ARM64 and Windows execute both a shallow and a spilling program in CI.
