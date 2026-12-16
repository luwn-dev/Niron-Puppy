# Core V4 — structured branches and linear split/merge

Native Linux x86-64 verifier, 1169-byte ELF, SHA-256:
f5f0a347cea0193b06fe4b0bf57ff32bef1ac21c6a4cf33b38c99bc03281e645.
3104-byte explicit frame + 8-byte return address. No heap, recursion,
runtime output or external tool dependencies after materialization.
Canonical NAS0 and hex reproduce the native image; .S is an independent
assembly audit.

## Protocol

Little-endian u64 fields. Header (N, W, token count T, packed extent).
N > 0, W in 1..64, T in 1..64, N*W fits u64, extent = ceil(N*W/8).
T descriptors (parent ID, first element, element count) follow.
IDs are zero-based descriptor ordinals. Root ID 0 is (0,0,N).
Each other descriptor references a strictly earlier parent and a positive
strict subrange of that parent. Descriptors alone confer no ownership.

Then zero or more records (opcode, a,b,c), each 32 bytes, until exact EOF:

| Opcode | Operation | Arguments |
|---|---|---|
| 1 | Acquire root | all zero |
| 2 | Release root | all zero |
| 3 | Split | parent, left, right |
| 4 | Merge | parent, left, right |
| 5 | Exclusive access | token, relative first index, positive count |
| 6 | If | all zero |
| 7 | Else | all zero |
| 8 | End-if | all zero |

Acquire requires an empty active set. Release requires the root alone.
Split consumes an active parent and produces two inactive direct children.
Their ranges must exactly partition the parent, left then right; the
boundary must be divisible by 8 in physical bits (absolute element
position times W). Merge consumes those active siblings and restores
their inactive parent. Access requires an active token and a checked
in-range relative index interval. Thus active tokens always partition
the acquired root into physically disjoint spans; no logical-only split
can authorize two independent writes to a shared byte.

If snapshots the active set; Else saves the then result and restores
the incoming set; End-if requires both outgoing sets to be identical.
Both arms are checked regardless of any future runtime condition.
Nested structured branches supported to depth 64. Every If requires
an Else, including an empty one. All ownership must be released and
all branches closed at EOF. No implicit merges or drops. An empty
program is valid. Operation count has no built-in fixed limit; callers
must impose a compilation time/input budget when necessary.

Exit 0 accepted, 1 I/O error, 2 invalid, 3 capacity/product overflow.
No stdout. No ticks, epochs or logical-time counters. Descriptor IDs,
active masks and branch snapshots are compile-time artifacts only.

## Scope

This is a restricted ownership-state checker, not full field typestate
or an executable generator. No runtime condition semantics, arbitrary
CFG, early returns, loops, shared read loans, dynamic indices, split
across a shared byte, multiple roots, or source-to-IR validation yet.
It does not prove that actual operations of a V3 program match its
certificate. Separate V3 lowering and V4 verification must be integrated
over a single typed IR before claiming safe compilation of branching or
split/merge programs. The sequential branch-record order is a control
flow witness, not a global causal clock. A later causal scheduler must
bind execution/completion to the checked ownership transfers.
