# Core V2 — checked packed operation plan to machine code

1030-byte native Linux x86-64 ELF, SHA-256:
eb5b90ae76e36696f262b48a30d1fbdd9395cde36a595a5040be305dc04d17fd.
Canonical NAS0 and independent GNU assembler audit. Compiler stack:
6088 bytes explicit frame plus one 8-byte return address. No heap.
This is the first restricted combined causal checker and native lowerer:
the same records that are checked are used to emit code, rather than
accepting a separate certificate and untrusted machine-code payload.

## Binary protocol

All fields are little-endian u64. Header: element count N, width W,
packed extent in bytes, event count E. N >= 1, W=1..64, E=1..64.
N*W must fit u64; extent must equal ceil(N*W/8) and be <=4096.
Each event is (predecessor mask, opcode, index, value).
Earlier event IDs only; exact EOF. All accesses refer to the same
implicit topos and therefore cannot mix distinct domain IDs.

- 0: join; index and value zero; no generated instruction.
- 2: write constant bits<W> value at index<N>. Index and width checked.
- 1: read index<N> and return its value; value field zero. Exactly one
  read, required to be the final event.

Compute physical byte spans for each access and transitive predecessor
closure as in V1. Reject every unordered overlapping pair with a write.
The same validated operation record generates instructions; no raw
addresses, arbitrary instruction input, or unchecked opcode escape.
The compiler stages up to 4000 machine bytes before exact EOF; errors
emit no code (except a possible prefix on output I/O error). Exit 0
success, 1 I/O, 2 invalid/conflict, 3 capacity or product overflow.

## Native target and trust boundary

Linux x86-64 SysV leaf with Crystal Static entry ABI: RSI is a trusted
live exclusive writable region of at least the checked extent; RDI
unused. Return u64 in RAX, only volatile registers; no explicit
runtime stack or allocation. Emits per-bit AND/OR byte operations and
a final reverse bit extraction. All displacements derive from checked
constant indices. Neighboring bits preserved. No runtime type/domain
tags, proof table, bounds branches or ownership counters. The final
machine code contains only the necessary address displacements, masks
and arithmetic. The plan describes one implicit domain, not arbitrary
source-level domain provenance. All emitted operations execute in the
supplied topological order (sequential witness); no physical parallel
scheduler or runtime synchronization is introduced. Proof applies only
to the supplied plan and assumes exclusive ownership at the trusted ABI
boundary. This does not prove the external caller, initial data region,
V0 acquire/release states, CFG, DMA completion or total application
memory. The wrapper must bind the actual region to the descriptor;
arbitrary unsafe Crystal payloads are not covered. No Windows or ARM64
lowering in V2 yet. The bit-by-bit unrolled emitter deliberately favors
auditability over compact output; byte-grouped emission is a future
optimization, with separate equivalence tests.

## Tests

Native image regeneration and independent assembly audit; independent
Python byte/bit model; full-width result and entire-region comparisons
for every width, random plans, causal rejection, invalid indices and
values, bounds, truncated/trailing data, exact capacity and generation
of a real executable via Crystal Static. Python is test-only.
