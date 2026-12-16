# Initial pinned import validation

Local Linux x86-64, GNU as/objcopy and Python 3.12. All 433 imported upstream files selected from Genesis (204), SDO (223) and Bootstrap (6) compared byte-for-byte against the pinned Git checkouts; no mismatches. Compatibility Windows seed HEX corrected to canonical 1536-byte upstream contents and compared against independently assembled source, not executed on Windows.

Passed: native bootstrap script (G0/NAS reproduction, P0 vs P2/P1 linking, L1/L0, native exit-42), all eight SHA256SUMS checks; Genesis native G0, repository layout, Fast, SIMD, bounds, P0/P1/P2 producer, L0/L1 linker; SDO native fused source (884-byte frontend; ARM output inspected only), V0, V1 and V4 regression suites.

Partial: Unified NAS x86-64 instruction (1856) and memory (2560) differential checks passed; ARM oracle was blocked by absence of Clang. Other combined suites and native ARM64/Windows execution not run in this environment. No claim of Puppy C self-hosting or GCC compilation. CI configuration repeats the tested native x64 subset.
