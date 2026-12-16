# Decoder comparison

Complete native ELF size (not RSS or runtime working memory). Stage0
[AMD64 hex0](https://github.com/oriansj/bootstrap-seeds/blob/master/POSIX/AMD64/hex0_AMD64.hex0)
uses filename arguments and a different, more permissive grammar. GNU
[basenc](https://www.gnu.org/software/coreutils/manual/html_node/basenc-invocation.html)
does not implement Genesis comments. Its dynamic libraries are excluded
from the 59,816-byte executable size. No world-record claim.

Initial comparison: five wall-clock runs, random data encoded as dense
uppercase HEX, file I/O, exact output checked, Linux x86-64 Intel Xeon
Platinum 8573C, GNU basenc 9.7.

| Decoder | ELF bytes | 16 KiB | 1 MiB |
|---|---:|---:|---:|
| Stage0 AMD64 | 229 | 16.47 ms | 994.87 ms |
| [Minimal (previous)](../archive/history/minimal-255/x86_64-linux.hex) | 255 | 16.45 ms | 1051.13 ms |
| [Minimal (current)](../genesis/seed/x86_64-linux.hex) | 250 | 17.94 ms | 1002.00 ms |
| [Fast (previous)](../archive/history/fast-344/x86_64-linux.hex) | 344 | 0.58 ms | 20.46 ms |
| [Fast (current)](../genesis/fast/x86_64-linux.hex) | 319 | 0.61 ms | 17.52 ms |
| GNU basenc | 59816 | 3.05 ms | 7.67 ms |

Second comparison with SIMD, same environment, separate five-run median
and seed for random data. Formatted input contains spaces between bytes
and a comment every 32 bytes. GNU basenc measured only on dense input.

| Decoder | Dense 16 KiB | Dense 1 MiB | Formatted 16 KiB | Formatted 1 MiB |
|---|---:|---:|---:|---:|
| Minimal 250 | 15.393 ms | 1219.309 ms | 21.518 ms | 1651.470 ms |
| Fast 319 | 0.587 ms | 15.610 ms | 0.647 ms | 20.261 ms |
| SIMD 628 | 0.319 ms | 6.105 ms | 0.688 ms | 25.393 ms |
| GNU basenc | 2.558 ms | 8.497 ms | — | — |

Measurements include process startup and file I/O; cache state and host
load are uncontrolled. Differences between runs are expected. SIMD is
not uniformly faster; Fast remains the general bulk default. Reproduce
using `python tests/benchmark.py`; optionally supply a local Stage0
executable using `--stage0 /path/to/hex0`. No competitor source copied.

## Native NAS comparison (2026-11-30)

All sizes are complete Linux x64 executable files. Local CPU Intel Xeon
Platinum 8573C, GNU Binutils 2.44, seven runs, median wall-clock including
process launch and file I/O. A workload repeats a near jump to the same
defined label 1024 or 8192 times. Stage0 syntax uses :A and %A; NAS0 uses
@00 and %00; GNU as uses {disp32} jmp start. Each output is compared
against independently computed little-endian rel32 offsets (5120 or
40960 bytes). NAS0 fits the 64 KiB input bound in both cases.

| Tool | ELF bytes | 1024 jumps | 8192 jumps |
|---|---:|---:|---:|
| Stage0 hex1 | 622 | 5.7889 ms | 43.1101 ms |
| Baseline NAS0 | 827 | 1.6232 ms | 1.5729 ms |
| Compact NAS0 | 805 | 1.5905 ms | 1.6832 ms |
| GNU as + objcopy | 795184 + 159568 | 6.2855 ms | 12.6653 ms |

Stage0 image independently materialized from
[upstream hex1_AMD64.hex0](https://github.com/oriansj/stage0-posix-amd64/blob/master/hex1_AMD64.hex0),
SHA-256 c264a212d2b0e1f1bcf34217ed7876bb9324bd7e29cd902bb1cad4d9f45f1cf8.
Use only trusted valid benchmark inputs with this historical competitor;
its grammar and diagnostics differ. GNU as creates an object file,
objcopy extracts .text, and library sizes are excluded. Results are not
isolated parser costs; startup, input syntax and I/O paths differ.
No competing code or binary is included in Genesis.

CI run [46367225819](https://github.com/LuwnFM/Niron-Genesis/actions/runs/46367225819),
separate environment, same seven-run rel32 workload:

| Tool | 1024 jumps | 8192 jumps |
|---|---:|---:|
| Baseline NAS0 | 1.4913 ms | 1.6009 ms |
| Compact NAS0 | 1.5399 ms | 1.5874 ms |
| GNU as + objcopy | 3.9821 ms | 8.9248 ms |

Full NAS3 -> NAS2 -> NAS1 -> NAS0 pipeline, 128 repetitions of movabs,
store and add plus ret, exact 2689-byte output: baseline 1.7903 ms,
compact 1.7608 ms (CI). This is effectively similar performance;
no consistent speed gain is established by compacting the instructions.

Run `python tests/benchmark_nas.py --stage0-hex1 /path/to/hex1`
to compare local tools. Python is test-only. For context:
[Helix trust chain](https://299bytes.com/trust-chain/) publishes hex0,
hex1, hex2, catm and M0 sizes totaling 4423 B. The compact Genesis
G0/NAS chain totals 4951 B, but the roles, macro and linker support
and full compiler scope differ. [GNU as](https://sourceware.org/binutils/docs/as.html)
and [NASM](https://www.nasm.us/doc/nasm01.html) are feature-rich general
assemblers; no claim that Genesis replaces them.

### Extended same-output pipeline measurements

[CI run 46367780105](https://github.com/LuwnFM/Niron-Genesis/actions/runs/46367780105),
seven-run medians including process startup and I/O. The full pipeline
assembles 128 or 512 repetitions of movabs rax,42; store rax at rsp+0
with disp32; add rax,rcx; followed by ret. GNU as receives the equivalent
Intel-syntax assembly with forced disp32 and objcopy extracts .text.
All outputs equal the independently specified 2689/10753 machine bytes.
No claim of equivalent source language breadth.

| Full pipeline | 128 | 512 |
|---|---:|---:|
| Original NAS | 1.3069 ms | 2.5039 ms |
| Compact NAS | 1.3244 ms | 2.4439 ms |
| GNU as + objcopy | 3.1756 ms | 4.2351 ms |

| Stage | Original (128) | Compact (128) | Original (512) | Compact (512) |
|---|---:|---:|---:|---:|
| NAS3 | 0.2761 | 0.3524 | 0.4104 | 0.3503 |
| NAS2 | 0.2811 | 0.2819 | 0.3843 | 0.4473 |
| NAS1 | 0.6069 | 0.5708 | 1.2509 | 1.2511 |
| NAS0 | 0.3378 | 0.3380 | 0.3802 | 0.4050 |

Stage-wise times in ms are medians on identical intermediate input,
measured independently; their sum need not equal the full pipeline
median. Submillisecond differences can reflect process startup and host
load. This shows a size benefit, not a consistent speed benefit.
Rel32 control in the same CI: original 1.5646/1.5318 ms,
compact 1.5298/1.5562 ms, GNU as + objcopy 3.4096/7.3751 ms
(1024/8192 jumps). All jobs passed.

Historical seed sources, canonical images and digests: [archive/history](../archive/history/README.md). Historical NAS profiles and rejected research candidates: [archive](../archive/README.md). These are comparison references, not release binaries.
