# Core V6 — automatic causal scratch placement

Native Linux x86-64 ELF, 1219 bytes, SHA-256:
38bed0c5c68f9c2d12068accdaca43f5129c0e9e59c68f2a20a1734d2820e7c2.
Explicit frame 8248 bytes plus one 8-byte return address. No heap.
Canonical NAS0 and hex reproduce the native image; .S is an independent
assembly audit.

Input uses the V5 protocol with a different descriptor triple:
(N, W, alignment) instead of (offset, N, W). Header is the maximum arena
budget, domain count, event count (all little-endian u64). Domain/event
counts 1..64, arena <=4096, N>0, 1<=W<=64, alignment a nonzero power of
two <=4096. Product N*W and byte extent checked. All event records have
the same six u64 fields and semantics as V5, except each declared domain
must have exactly one acquire-to-release lifetime. Exact EOF.

For each domain, every operation must causally follow its previous
operation. All domains must be released. Exactly one read result; the
element must have been written earlier in the same domain/lifetime.
Indices, domain identity, value width and opcodes are checked.
These are private scratch objects with no observation of the final raw
arena, no externally visible addresses and no external side effects.
Only the return value is observable. A later fresh scratch object may not
read old data from another domain. The backing byte storage must be
initialized and writable for read-modify-write operations, e.g. BSS.

Compute transitive predecessor sets, acquire ancestors and release event
bits. Two domains may share physical bytes only if release of one is a
strict ancestor of acquire of the other. Mere record order is insufficient.
Greedy first fit in descriptor order chooses the smallest aligned offset
avoiding all previously placed interfering regions. On overlap, advance
to the aligned end of the conflicting region and restart the scan.
The output is exactly a V5 request: arena budget replaced by actual
extent, descriptors replaced with (offset,N,W), event records unchanged.
The V5 lowerer rechecks physical alias and ownership safety and emits
native code from those same records. The consumer must require successful
exit from BOTH stages. Alignment of offsets is relative to an arena base
aligned to the greatest required alignment. Crystal Static / Stream ELF
use at least page-aligned RW bases on x64 Linux.

No tick counters, runtime ownership metadata or address values in safe IR.
Exit 0 success, 1 I/O, 2 invalid, 3 capacity/overflow or no fit in the
deterministic greedy ordering. No output before validation and placement;
I/O error may leave a prefix. A greedy failure does not prove that no
other placement exists. V5's 4000-byte payload cap is checked separately.
Not yet a full allocator: no split/merge, CFG, multiple lifetimes per
domain, initialization of arbitrary fields, dynamic indices, parallel
execution, device completion or automatic insertion of causal edges.
The final executable still requires a trusted binder for the aligned
arena and exact extent. No closed native image driver yet.

Tests independently enumerate candidate offsets and causal reachability,
check rejection of missing initialization and domain mismatches, compare
native return values with different backing bytes, and execute a real ELF
using a 4096-byte BSS reused for two 4096-byte domains.
