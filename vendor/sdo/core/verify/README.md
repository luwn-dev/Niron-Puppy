# Core V0: finite causal region certificates (4D/6D)

Native x86-64 Linux checker, 706-byte ELF. Reproduced by G0/NAS0;
GNU as/objcopy only independent audit tools. SHA-256:
295ef702074d2a67222ed53d771a02617ca9c71afae16ed2aedbd1b2a5e8c87e.

This is the first restricted native semantic checker, not a Niron parser,
compiler, full ownership verifier or proof of arbitrary machine code.
It verifies a supplied finite region-operation certificate. All described
regions are disjoint; all operations on one region are conservatively
serialized by explicit causal reachability. Independent regions need not
be ordered. No global clock or tick. Record numbering is a topological
witness, not logical or physical time.

## Wire format

All fields are little-endian unsigned 64-bit integers. Exact EOF required.
Header: arena byte budget, region count, event count. Counts 0..64.
Then region records (offset, size) in nondecreasing address order; size > 0,
no overlap, no overflowing end, end <= arena budget. The budget covers
only described arena, not stack, code, runtime or OS.
Then event records (direct predecessor bitmask, opcode, region ID,
relative offset, size). Bit i refers to zero-based event i; only earlier
record IDs are legal predecessors.

| Opcode | Meaning | Required fields |
|---|---|---|
| 0 | join / abstract causal event | region, offset and size zero |
| 1 | acquire exclusive region token | region ID, offset and size zero |
| 2 | access within acquired region | region ID, offset, nonzero size |
| 3 | release exclusive region token | region ID, offset and size zero |

All regions start inactive. Acquire needs inactive, access/release active.
Each operation on a region must causally follow the preceding operation
on that region (directly or transitively), including reacquire after release.
Every region must end inactive. Access end is checked with unsigned
overflow detection. Closure C[i] = {i} union C[p] for direct predecessors p.
The previous region operation must be in C[i] minus {i}. Thus for a
validated certificate, operations on each region form a causal chain;
distinct regions are disjoint. No assumption of concurrent safety is
made from their order in the file.

Exit 0 accepted; 1 I/O error; 2 malformed or invalid certificate;
3 capacity/arena arithmetic limit. No stdout. 2088 bytes explicit stack
frame plus at most one 8-byte return address. No heap, recursion or
input-sized allocation. Counts are an explicit V0 proof capacity (not a
language limit); >64 is rejected, never silently accepted. The finite
bitset closure is O(E^2) worst-case and O(E+R) words; actual memory is fixed.

## Scope and trust boundary

A certificate may omit operations of a real application. Acceptance
therefore says nothing about an arbitrary ELF or source file until a
verified lowering binds all actual operations, widths, edges and effects
to the certificate. No ownership identity per consumer, split/merge,
shared read loans, alternative control-flow paths, loops/credits, DMA
completion, alignment/type checks, overlapping lifetime reuse or SEC
integration yet. A join record is only an abstract event, not an actual
runtime synchronization mechanism. Do not equate release in the certificate
with proof of physical device completion. The next steps are typed
operation IR and translation validation, then per-path state at CFG joins
and bounded cyclic templates. No law in ARCHITECTURE.md is weakened.

## Test

python tests/test_core_verify.py

Independent Python reference uses sets (not native bitset algorithm),
positive/negative cases, random finite certificates and topological
permutations. Python is test-only. Native checker source .nas0 has
47 symbolic branch/call fixups. Current native host Linux x86-64 only.
