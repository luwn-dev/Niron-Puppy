# NAS F2-Sparse

Optional Linux x86-64 native ELF, 3842 B (+206 B versus F1-C).
Modes 0–3 and a, same public contracts, virtual limits and error
precedence. Fixed frame 139328 B, +16 B versus F1-C. No heap.
Canonical HEX and symbolic NAS0; independent .S audit.

In full mode NAS1 writes raw bytes from the low end of the existing
64 KiB buffer and marker events from its high end. Each event is
(offset u16, label u8, ASCII marker u8). With r raw bytes and s events,
3r+4s<=65536 implies r+4s<=65536. The streams cannot overlap. Any
event's logical output position is <=65532 (its own virtual size is 4);
the final output extent is stored separately as u32.

NAS1 completes validation before numeric checks. Pass one copies
raw gaps, records definitions and checks alignment; pass two processes
only marker events, in original source order. No repeated raw-byte
walk or copy. With no events, the validated raw stream is already the
complete output, bypassing numeric assembly. No additional allocation.
The first pass still uses the original placeholder emission and the
second pass retains the original undefined-label/range checks.
The private representation is not an external input format.

F1 uses 2r+2s bytes, F2 r+4s; F2 is smaller when r>2s, i.e.
event fraction <1/3. At 15% events the theoretical live representation
is 27.5% smaller; raw-only saves 50%. The reserved frame does NOT
shrink. For dense events it can use more intermediate bytes.

## Results

[Research CI](https://github.com/LuwnFM/Niron-Genesis/actions/runs/46382755265):
1088 scenarios in five modes, 35804 independent instruction/memory
encodings, four real canonical Genesis images reproduced exactly.

31 shuffled runs per workload; wall-clock medians in ms, startup and
pipe I/O included, exact outputs/status checked:

| Workload | F1-C | F2 |
|---|---:|---:|
| Raw 21845 | .64765 | .60401 |
| RET 16384 | .70261 | .68183 |
| Mixed 512 groups | .41589 | .39799 |
| Jumps 8192 | .61153 | .65767 |
| ARM 1500 | .51956 | .48293 |
| Real Unified | .41237 | .40970 |
| Real F1-C | .41966 | .40638 |
| Real A2 encoder | .22950 | .22049 |
| Real A2 decoder | .20318 | .19925 |

Modest measured benefits on raw/mixed input, regression on dense
jumps; differences on real images are small. The initial 3793 B
candidate (before raw-only fast path) passed the earlier CI
46382445659. Do not infer a consistent incremental improvement
from separate benchmark runs. F1-C remains the smaller default
binary profile. F2 is an optional measured tradeoff, not a universal
speed or size winner. The remaining NAS3/NAS2 textual boundaries
are unchanged. Future: optimize event dispatch, remove upstream
intermediate text, measure actual trace density and peak workspace.
