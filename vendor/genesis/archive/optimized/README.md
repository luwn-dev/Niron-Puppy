# Compact NAS profiles

Archived compact machine images, keeping the original genesis/ stages
as regression references. All stages accept the same input/output contracts,
including 64 KiB bounds, exact output, status codes, register/operand checks,
symbols and relocation ranges.

| Stage | Baseline | Compact |
|---|---:|---:|
| NAS0 | 827 B | 805 B |
| NAS1 | 1344 B | 1335 B |
| NAS2 | 1443 B | 1382 B |
| NAS3 | 1213 B | 1179 B |
| Total | 4827 B | 4701 B |

Compact chain including Minimal: 4951 B. No extra memory reservation.
Changes: shorter syscall result checks (bounded reads/writes and errno),
byte-width tests where the low byte determines the result, compact nibble
processing, no padding in NAS2's opcode table, and branch relaxation.
All four retain independent readable .S audits and symbolic NAS0 sources.
The original higher-stage syntax remains supported. The compact profiles
are optional; no change to the default chain until downstream validation.

Run `python tests/test_nas_optimized.py` for direct differential tests,
independent assembler audits, native reproduction and encoding oracles.
Run `python tests/benchmark_nas.py` for measured same-output medians.
