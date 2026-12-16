# NiCE-Adaptive A2 — fixed-block selection

Native Linux x86-64 encoder 1199 B, decoder 878 B. Together 2077 B
including ELF headers. A0 and A1 remain unchanged. A2 uses size-first
selection only, not A0's externally supplied cost-first policy.

Input: three little-endian u64 words (record count n, maximum framed
output bytes, allowed format mask 1..31), then exactly n dense
(value,rank) pairs, rank 0..20, EOF. n<=21845. Choose shortest allowed
global A0 frame or mode 5 frame, ties favor global. Mode 5: same 9-byte
header (5,n), then consecutive groups of min(256,remaining) records.
Each group has a one-byte mode 0..4 and its ordinary A0 payload, with
canonical tail padding. No nested mode 5, no empty mode 5. Per-group
ties favor lower mode ID. Decoder also reads ordinary A0 modes 0..4.
Frame capacity 46430 bytes; reject larger input. No version/checksum;
experimental protocol, not authentication. Status 0/1/2/3 as A0/A1.

Exact selection proof: for a fixed partition into blocks, additive
payload length plus one byte per group means choosing a local minimum
in each group minimizes the sum. Compare that sum with global minimum,
including the common 9-byte header. This is optimal within this
candidate set, not among arbitrary partitions or CPU time objectives.
No valid allowed global mode implies no valid block plan: either the
mask is raw-only and a nonzero rank exists, or at least one of modes
1..4 admits every validated input. Therefore selected output never
exceeds the worst global frame (46430 B). Encoder validates all ranks
before selection, checks actual encoded length, stages output.
Decoder checks each block and exact EOF, stages output. Fixed encoder
frame 90432 B plus at most 16 B scratch, decoder frame 90144 B.
Input [24,43714), output [43728,90158), plan at 90240, <=86 mode bytes.
No heap. No F1-C replacement or reserved RAM reduction.

Local 21-run medians (ms, process start and pipe I/O, 21845 records):
| Workload | A0 bytes | A2 bytes | A0 encode | A2 encode | A1 decode | A2 decode |
|---|---:|---:|---:|---:|---:|---:|
| Raw | 21854 | 21854 | .2464 | .2546 | .2346 | .2825 |
| Random ~15% markers | 26648 | 26648 | .3698 | .3962 | .3704 | .3561 |
| All markers | 34961 | 34961 | .2394 | .2730 | .2599 | .2542 |
| Alternating 256-record regions | 31358 | 28711 | .2463 | .2546 | .2433 | .2358 |

Local measurements, not guaranteed speedups. A2 reduces clustered
frame by 2647 B (~8.44%), but selection adds scanning work.
2795 differential selections, 683 truncations and 500 mutated frames
passed locally. CI additionally audits HEX/NAS0/.S. Run
`python tests/test_nice_blocks.py`. Future: variable boundaries with
switch costs, calibrated timing and actual NAS traces.

Full initial A2 CI passed: https://github.com/LuwnFM/Niron-Genesis/actions/runs/46382429346 . Reproduce same-workload median measurements with `python tests/benchmark_nice_blocks.py` (random seed differs from the initial local table). Extended decoder tests cover all neighboring mode pairs and arbitrary frames with independent re-encoding.
