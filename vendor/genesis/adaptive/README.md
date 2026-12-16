# NiCE-Adaptive A0

Native adaptive representation selector and encoder, 1026-byte Linux
x86-64 ELF (120-byte headers included), SHA-256:
e407fcdd3fae65063b63830c18e19dd168b0faebc7aa4fe6c2f16a74191efceb.

No heap, libc, dynamic loader or external assembler in the production
path. Explicit stack frame 90256 bytes plus at most 16 bytes call/push
scratch; input, output and size table disjoint. This is a fixed workspace,
not an actual reduction in NAS reserved RAM. Not part of default F1-C.

## Protocol A0 (experimental)

Little-endian header of nine unsigned 64-bit words:
n, maximum **framed output** bytes, policy (0=size first, 1=cost first),
allowed format bitmask (1..31), and five total cost estimates indexed by
format ID. Then exactly n pairs of payload byte and dense rank 0..20,
followed by EOF. n<=21845, including zero. ASCII F1 tags are not accepted
as ranks. Costs are caller-provided unsigned ordinal estimates for this
workload/platform (e.g. total estimated ns); no hidden timing model or
claim that they predict actual speed. A zero cost is legal. The allowed
mask is a hard constraint. A budget is for the output, not workspace.

| ID | Name | Exact payload bytes |
|---:|---|---|
| 0 | NiCE-8 | n; only if all ranks zero |
| 1 | Dense16 | 2n |
| 2 | NiCE-P | ceil((9n+5s)/8) |
| 3 | NiCE-M8 | n+ceil(n/8)+s |
| 4 | NiCE-B5/64 | 8ceil(n/5) |

s is the exact count of nonzero ranks, established by scanning all input.
All frame sizes include a nine-byte header: format ID byte then n as
little-endian u64. No size field, magic, version or checksum in A0;
not a stable public wire format. The payload matches NICE_BLOCKS.md.
Partial tail groups are canonical; zero bit padding in prefix.
The output encoder checks actual emitted length against selected size.
Output is staged until validation and selection succeed.

Select lexicographic minimum (frame bytes, supplied cost, ID) for
policy 0, or (supplied cost, frame bytes, ID) for policy 1, among feasible
formats. No weighted arithmetic or overflow of arbitrary cost values.
Return 0 success, 1 I/O failure, 2 invalid input, 3 count/budget limit or
no allowed feasible format. EINTR retried; exact EOF required; discard
output on any failure. A0 emits a self-describing frame. Use [A1](decode/README.md) for checked native decoding; do not pass arbitrary external frames directly to trusted research decoders. Existing kernels require
validated length/ranks/tails and accessible guard bytes.

The full selector is exact within these five candidates and the supplied
cost table, not a global compression optimum or proof of CPU speed.
No dense13, balanced 9/13/14, SIMD, adaptive per-block switching,
CPU calibration or SDO lowering yet. No runtime format metadata is
needed if a future compile-time proof fixes representation in typed IR;
A0 deliberately includes nine bytes for standalone frame decoding.

```sh
./g0 < adaptive/x86_64-linux.hex > nice-adaptive
chmod +x nice-adaptive
./nas 0 < adaptive/x86_64-linux.nas0 > nice-rebuilt
cmp nice-adaptive nice-rebuilt
python tests/test_nice_adaptive.py
```

The test-only Python model enumerates all feasible alternatives and
compares exact frames/statuses. Canonical HEX, NAS0 and independent
assembly audit. Local native differential run: 6112 cases.
