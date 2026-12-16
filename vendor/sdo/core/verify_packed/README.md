# Core V1 — finite packed-byte conflict certificates

630-byte native Linux x86-64 verifier, 2080-byte frame plus one 8-byte return
address. No heap, recursion or runtime output. SHA-256:
57d556c508ff3d9caf1c6b87cd89e4f9e5aac5cb514c2417fd66f9333a694fd9.
Canonical NAS0 reproduces the image (38 symbolic fixups); the .S file is
an independent audit description.

Input is a finite certificate for a **single** contiguous packed topos.
All fields are little-endian u64. Header: element count N, width W, exact
packed extent in bytes, event count E. N >= 1, 1 <= W <= 64,
N*W must fit u64, extent = ceil(N*W/8), E <= 64.
Each event consists of (predecessor bitmask, opcode, first index, count).
0 = abstract join (index and count both zero), 1 = read, 2 = write.
Read/write requires count > 0 and first+count <= N without overflow.
Only earlier event numbers may be predecessors. Exact EOF.

For an access to the half-open element range [i,i+k), its physical
footprint is [floor(i*W/8), ceil((i+k)*W/8)) in bytes.
All distinct pairs of accesses with overlapping footprints and at
least one write must be causally ordered. The checker constructs the
transitive closure of predecessors and tests earlier conflicts. Shared
reads and disjoint physical-byte ranges require no ordering edge.
Thus different logical elements sharing one byte cannot be independently
written or read/written under a non-atomic RMW implementation. Event
numbering is a topological witness, not a tick or a clock.

Exit 0 accepted, 1 I/O, 2 invalid/conflict, 3 capacity or product overflow.
No stdout. Capacity 64 events is a prototype bound, not a language limit.
Time O(E^2), state O(E) fixed at the bound. A certificate cannot establish
that the real operation finishes when its abstract event does. This checks
conflicts of the supplied access descriptors, not ownership acquisition,
domain provenance, ABI base validity, arbitrary machine code, multiple
aliased views, CFG alternatives, loops, DMA completion or translation
validation. V0 and V1 are separate verifiers; their integration with typed
IR and T1/T2 is still required. Certificates are compile-time artifacts
and never included in executable payloads by these verifiers.

Tests: independent set-based reference, all widths, random graphs,
transitive edges, boundary arithmetic, invalid descriptors, exact EOF,
permutations and byte-for-byte native reproduction.
