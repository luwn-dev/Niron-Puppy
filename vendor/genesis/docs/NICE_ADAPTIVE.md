# NiCE-Adaptive — Niron Cardinality Encoding, adaptive selection

NiCE-Adaptive is the adaptive extension of NiCE (Niron Cardinality Encoding). For a finite candidate set F, exact
encoded lengths L_f(x), admissibility predicates A_f(x), budget B, and
externally calibrated cost estimates T_f(x), define:

F_valid(x) = { f in F : A_f(x) and L_f(x) <= B }.

A0 scans validated ranks once, calculates n and nonzero count s, and
enumerates all five modes. Its exact objective is lexicographic
min (L_f,T_f,id) or min (T_f,L_f,id). Because every feasible member is
visited once, the maintained minimum is optimal within this candidate
set by induction; no assertion of global Pareto optimality or actual
time minimization follows from estimated costs. Stable ID breaks ties.
The 9-byte frame is included in L_f, and arbitrary u64 costs are only
compared, never added or multiplied. n<=21845 bounds all length
arithmetic. Worst output = 9+2*21845+ceil(21845/8)=46430 bytes;
the output area [43776,90206) ends before size table at 90208.
Input ends at 72+43690=43762. No heap, no global ticks.

Example: n=21845, s=3280. Including framing:
raw invalid, dense16=43699, prefix=26635, mask=27865,
B5/64=34961. A size-first unrestricted selection is prefix.
A cost-first selection may prefer dense16 if the supplied cost says
it is faster and budget allows it. With B=27000, only prefix fits.
For s=0 raw8=21854 is minimum. For s=n, B5/64=34961 is smallest
of the five. These are exact lengths, not time measurements.

## Plan

A0 is a standalone native encoder; leave the validated F1-C hot path
unchanged. A1 adds a strict native frame decoder (808 B) with canonical tail,
length and rank validation and initialized guard bytes for prefix loads. Next
compare encode+decode+conversion cost against F1-C on actual NAS
traces, not just synthetic density. Measure per CPU; carry cost model
provenance and avoid assuming any one format always fastest. Evaluate
NiCE-13, balanced prefix and sparse rank planes if their total cost
improves. Compile-time SDO specialization should erase format choice
where static context proves it; retain an operational tag if mixed
runtime formats need one. Integrate with 6D Law/8D Goal/0D Crystal
only after semantic and budget checks; do not claim that A0 already
implements these SDO dimensions.

See [A0 protocol and native implementation](../adaptive/README.md),
[NiCE experiments](NICE.md) and [block research](NICE_BLOCKS.md).

## A1 validation

A0 full CI: https://github.com/LuwnFM/Niron-Genesis/actions/runs/46378444267 .
A1 full CI: https://github.com/LuwnFM/Niron-Genesis/actions/runs/46379216583 .
Both completed successfully; 1214 A0/A1 round-trips and 3000 random
frame soundness cases, plus canonicality/bounds checks. A0 and A1 together
use 1834 executable bytes. The cost-first policy still requires external
estimates; frame budget is not a reduction in compiler workspace.

## A2 fixed-block candidate

[A2](../adaptive/blocks/README.md) chooses the shorter global A0 frame or independently optimal fixed 256-record blocks including one mode byte per block. Size-first only; ties preserve global. 1199 B encoder, 878 B decoder. Clustered synthetic input shrank 31358 to 28711 B; uniform input retained the global format. Variable boundaries, time calibration and SDO integration remain future work.

## Sparse NAS follow-up

[F2-Sparse](../fused/sparse/README.md) uses context-specific representation (raw bytes + explicit position events) instead of encoding a category per raw byte. It is an optional measured profile, not an A2-selected encoding or a change to the default chain. The fixed workspace is not reduced.
