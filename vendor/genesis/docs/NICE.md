# NiCE — Niron Cardinality Encoding

NiCE is a project method for exact, context-aware representation
selection using cardinality, cost and equivalence proofs. The
fixed-width bound ceil(log2 N) is standard information theory,
not a new theorem. Coverage and semantics are hard constraints.

## Bounds and corrections

For 21 categories and 256 values, N=5376, w=13. A 13-bit record
can represent 32 categories, leaving 11 unused dense category codes.
A raw byte known to be non-relocating needs only eight bits.
F1 stores an ASCII tag (or zero) and payload, not a dense 5-bit
category. A conversion is required to pack tags. F1 uses 16 bits;
13 bits saves 18.75% of record bytes (ignoring final rounding).
16 bits is 23.08% larger than 13 bits. A generic 65536-byte
buffer holds 32768 16-bit records or 40329 13-bit records.
But the NAS virtual text cap is unchanged: at most 21845 raw
records, so the extra capacity does not admit more programs.
For that maximum, F1 uses 43690 bytes, ideal dense NiCE-13
35499 bytes (including final byte rounding). The actual split-plane
implementation reserves a full payload area and padded tag area in
the existing buffer; it does not shrink the 139312-byte stack frame.

For mnemonic key length k in 1..9 and expansion length e in 0..4,
45 combinations need at least 6 independent fixed bits. F1-C uses
one byte (k | e<<4) instead of two, cheap extraction and no lossy
quantization. A zero key length terminates the table.
The raw two-character fast path is separately justified from the
actual mnemonic/prefix alphabet: only :,% ,!,& can start a valid
two-character non-HEX token. No valid short form begins with any
other byte >= ASCII '0'. Invalid raw tokens still reject.

## Three native experiments

| Profile | Full ELF bytes | Representation |
|---|---:|---|
| F1 baseline | 3659 | 16-bit records, separate length fields |
| F1-C (headers) | 3636 | 16-bit records, packed lengths, raw fast path |
| NiCE-13 planes | 3806 | 8-bit payload + 5-bit category plane; raw-only fast path |
| NiCE-E escape | 3642 | prefix code, 1 byte raw except FE, 2 for FE, 3 for marker |

NiCE-E has length r+f+3s for r raw records (including f literal FE)
and s marker records, compared with 2(r+s) for F1. It is smaller
when f+s<r, equal at f+s=r, larger otherwise. Prefix-free on the
5376 alternatives; no external decoder necessary for internal use.
Worst-case storage and actual speed still matter.

All three candidates tested in the same CI at research commit
6528d767d90328b577c6e6d6793678481dd85996:
https://github.com/LuwnFM/Niron-Genesis/actions/runs/46375351233 .
879 scenarios in all five modes, independent ISA oracles, 43008
finite category/value/bit-phase checks and a prefix-code check.
All three jobs passed. Medians in milliseconds, 21 runs with shuffled
profile order, exact byte/status comparisons, process startup and pipe I/O:

| Workload | F1 | F1-C | NiCE-13 | NiCE-E |
|---|---:|---:|---:|---:|
| 21845 raw bytes | 4.27109 | 0.86269 | 0.78506 | 0.88140 |
| 16384 ret mnemonics | 1.10994 | 1.12589 | 1.08119 | 1.13348 |
| 21845 literal FE | 4.29974 | 0.90094 | 0.80763 | 0.87518 |
| 512 mixed groups | 2.31730 | 0.61826 | 0.57452 | 0.62165 |
| 8192 named jumps | 1.08278 | 1.10165 | 1.14760 | 1.12272 |
| 1500 mixed ARM relocations | 1.81553 | 0.85415 | 0.84925 | 0.85518 |

Most of the gain comes from raw-token specialization shared by all
three candidates, not 13-bit packing alone. F1-C improves image size
and the measured raw/mixed workload times; ret and named-jump medians
are slightly higher. Adopt F1-C as optional compact F1; keep F1 and
Unified for comparison. NiCE-13 and NiCE-E are preserved as [archived source experiments](../archive/research/README.md).
NiCE-13 is 170 bytes larger than F1-C and 147 larger than F1.
It has useful raw-only specialization but no demonstrated reduction
in reserved RAM or universal speed advantage. NiCE-E is six bytes
larger than F1-C and has no consistent time benefit. Do not select
either solely because individual records are smaller.

The +123 bytes of F1 relative to Unified cover several changes
(buffer exchange, record path, binary templates); they are not the
cost of one parser. Neither a one-cycle load nor an 80–150-byte
universal unpacker estimate is guaranteed. F1 is a candidate tradeoff,
not a proven global Pareto optimum. Unaligned/cross-line accesses,
cache, dependency latency and CPU matter. Auditability is a design
goal, not a mathematical impossibility for packed formats: deterministic
decoders, explicit record boundaries and independent tests can help.

External distribution can use packed relocation records if actual
artifact semantics match; ordinary machine-code seed images are already
8-bit bytes, not 13-bit records, so this is not compression of arbitrary
ELF. SIMD packing is a future measured experiment, not a guaranteed
few-cycle implementation. Exact block geometry (8 records = 104 bits)
does not prove a vector instruction count. Choose NiCE only where total
image/workspace/time benefit is established. No new dependency on an
external decompressor in the trusted seed.

## Block and entropy research

[Native prefix, sparse mask and base-21 block experiments](NICE_BLOCKS.md) compare exact encoded lengths and isolated kernel timings. F1-C remains unchanged; no untrusted wire parser or whole-pipeline benefit is established.

## F1-16 layout follow-up

[Native dispatch experiments](../archive/research/F1_DISPATCH.md) compare direct record loads,
LODSW and sign-bit dispatch. Keep F1-C: the smallest candidate is only
one byte smaller and no consistent timing advantage was demonstrated.
