# Core V3 — typed disjoint domains, ownership and direct lowering

Native Linux x86-64 ELF, 1302 bytes; SHA-256:
1c6f2d4b8af581cc873981a9f1c930cebdb9c2ceb26716342bab21f54bb697b3.
Explicit compiler stack 7160 bytes + 8-byte return address, no heap.
Canonical NAS0 reproduction and independent .S audit.

## Protocol

All fields little-endian u64. Header (arena byte budget, domain count R,
event count E). Budget <=4096, R and E in 1..64. R descriptors follow:
(offset in bytes, element count N, bit width W). N>0, 1<=W<=64,
N*W must fit u64. Extent = ceil(N*W/8). Regions must be sorted by offset,
physically disjoint including padding, and inside the declared arena.
Domain ID is the descriptor's one-based ordinal.

Then E records (predecessor mask, opcode, domain ID, index domain ID,
index, value). Predecessor bits refer only to earlier events. Exact EOF.

| Opcode | Meaning | Fields |
|---|---|---|
| 0 | join | all fields except mask/opcode zero |
| 1 | read return value | matching domain IDs, valid index, value zero |
| 2 | write constant | matching domain IDs, valid index and bits<W> value |
| 3 | acquire | domain ID; index domain, index and value zero |
| 4 | release | domain ID; index domain, index and value zero |

Every domain starts inactive. Every operation on a domain must causally
follow its previous operation; transitive closure is checked, not merely
record order. Acquire requires inactive, release and access require active.
At exit every domain must be inactive, exactly one read must occur.
A read need not be last; subsequent writes preserve the returned register.
Different disjoint domains may have independent causal chains.
All checks occur before code is written to stdout; output limit 4000 B.
Exit 0 success, 1 I/O, 2 invalid, 3 capacity/overflow.
Discard partial output on any failure.

## Semantics and scope

The same validated records drive machine instructions. The generated SysV
leaf accepts the trusted arena base in RSI (Crystal Static ABI), returns
u64 in RAX, has no explicit stack, pointer-typed user values, runtime
proof table, dynamic bounds branches or ownership metadata. Static indices
are lowered to byte displacements. Only the result and observable writes
survive. Caller must bind a live exclusive writable arena of at least the
declared budget; no verification of arbitrary ABI callers is claimed.
Physical execution is sequential in a topological witness, not a global
tick semantics or actual concurrent scheduler.

V3 conservatively serializes all operations within a domain, even disjoint
ones. V1/V2 remain for finer packed-byte conflicts. This implements linear
acquire/release of whole domains in a finite straight-line plan, not
general split/merge, aliasing views, path-sensitive CFG, dynamic index
provenance, loops or source-language typing. Input domain IDs are an
internal IR contract, not authentication of an external frontend. Native
Windows/ARM64 lowering and a closed executable builder remain pending.
Prototype capacity is not a permanent language limit.
