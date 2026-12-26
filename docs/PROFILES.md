# Genesis profiles in Puppy

## Recommended community layout

Keep the standard **250-byte G0 and 3,536-byte Unified NAS** on the
default Linux x86-64 path. The pair totals 3,786 executable bytes before
Rung. This is a size measurement of two files. The initial trusted binary
is just G0, assuming its independently checked materialization.

Keep four standalone NAS tools for tracing, teaching and embedding.
The same input and output contracts are also available as modes 0–3
of Unified. Mode a composes them without four executable files.
The build should never require both variants in sequence.

## Reproduce the audit

Run `python3 tests/profiles.py build/g0` from the repository root.
This is a development check with Python and a temporary directory that
allows execution. Each native executable comes from pinned Genesis HEX.
The test records its size and SHA-256, compares intermediate output for
Rung and memory42, and checks the final bytes against Unified mode a.

| Linux x86-64 profile | Bytes | Use |
| --- | ---: | --- |
| Canonical G0 | 250 | Normal grammar, default |
| Experimental compact | 242 | Same grammar on the tested inputs, saves 8 bytes |
| Experimental HEX + LF | 222 | Dense hex digits and LF only |
| Fast / SIMD | 319 / 628 | Optional materialization tools |
| NAS0, 1, 2, 3 | 827 + 1,344 + 1,443 + 1,213 = 4,827 | Standalone filters |
| Archived compact NAS0–3 | 805 + 1,335 + 1,382 + 1,179 = 4,701 | Reference for size |
| Unified NAS | 3,536 | Five modes, default |
| F1-C / F2-Sparse / U0 | 3,636 / 3,842 / 3,913 | Experimental text pipelines |
| U1 | 861 | Typed records to raw code, requires a producer |

The 4,701-byte figure in the Unified notes uses the archived optimized
files. Unified saves 1,165 bytes against that set and 1,291 against the
four current standalone files. No speed ranking follows from these sizes.
The tests compare each of F1-C, F2 and U0 with Unified on two inputs.
U1 emitted the expected RET bytes for x86-64 and AArch64 from Linux
x86-64 and rejected a truncated record. The AArch64 result checks encoding
only. U1 has no textual symbol resolver or ELF driver. Count the producer,
symbol processing and link steps when evaluating it for a compiler.

## Optional initial seeds

The default path is unchanged. For an experiment, provide an independently
materialized executable matching the chosen file in
[vendor/genesis/genesis/seed/experimental](../vendor/genesis/genesis/seed/experimental).
The following examples derive candidates from a trusted G0 for comparison.

```sh
seed=vendor/genesis/genesis/seed/experimental
build/g0 < "$seed/x86_64-linux.hex" > build/g0-242
build/g0 < "$seed/hex-lf-x86_64-linux.hex" > build/g0-222
chmod +x build/g0-242 build/g0-222
PUPPY_G0_PROFILE=compact sh scripts/tinycc.sh build/g0-242 ../tinycc-0.9.27 build/tcc242
PUPPY_G0_PROFILE=hex-lf sh scripts/tinycc.sh build/g0-222 ../tinycc-0.9.27 build/tcc222
cmp build/tcc242/SHA256SUMS build/tcc222/SHA256SUMS
```

The 242-byte candidate agreed with G0 on 1,280 contextual byte cases.
The 222-byte version rejects spaces, comments and CR. Its optional path
uses tr to remove ASCII spaces from the pinned NAS dump. That format
conversion is an additional dependency. Both experimental routes matched
the default Core D, TinyCC A and final TinyCC hashes on the tested machine.
Only the default path was exercised through GCC.

## Branch review

Puppy's bootstrap/import-seed is an ancestor of main. Genesis
research/bootstrap-compact-audit is also behind its main. The compact
seed candidates and NAS experiments are already present in the pinned
snapshot. The older feature branches for Windows NAS and P0–P2 contain
no additional executable HEX or assembly sources absent from Genesis main
by blob comparison. The U1 branch has older generator and test variants.
See [archived trials](../vendor/genesis/archive/research/README.md)
and [typed fusion](../vendor/genesis/fusion/typed/README.md).
Keep the 344-byte AArch64 seed candidate for native platform testing.
No imported objects or release pins were changed.
