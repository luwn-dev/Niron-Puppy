# Puppy Core — self-host fixpoint (v1.0.0)

Status: **achieved** (2026-12-16).

`sh scripts/puppy-chain.sh selfhost` now completes the full loop:

```
A (cc dev build)  compiles build/puppy-core-single.c  ->  B
B (self-built)    compiles build/puppy-core-single.c  ->  C
cmp B C                                                    identical
```

Fixpoint hash (clean tree, no debug marks, no unused runtime helpers):

```
B == C sha256 635b7a4606dfabb78b6ed032300049c17f7a02b4b0bb0c3fa57d19c45a359ceb
```

`sh scripts/puppy-chain.sh all` runs: dev build, dev tests (exit42, arith,
negative), single-TU profile, Genesis smoke (G0 -> Unified NAS -> entry
fixture), and the A -> B -> C self-host fixpoint above.

## Bugs that were in the way (all fixed to reach the fixpoint)

- ternary `a ? b : c`: `conditional()` never consumed the `:` separator.
- chained member access after a call result (`f()->field`): `chain()` must
  know whether RAX holds an address of a variable (needs one load) or a
  value returned by a call (must not load again).
- array bounds limited to 1e6: the arena caps (1 MiB input, 8 MiB output)
  need bounds up to 16 MiB.
- undefined symbol for `puppy_syscall`: the lvalue probe emitted a stray
  relocation for function symbols; the probe now skips functions.
- string pointers / initialised globals shifted by 0x100: `elf_emit`
  padded from `code.n` instead of `ELF_CODE_OFF + code.n`, so `.rodata`
  and `.data` landed one header-size too far.
- C octal literals (`0755`) were parsed as decimal (`755`), producing
  unusable file modes for the compiler's own output.

## Reproduce

```sh
sh scripts/puppy-chain.sh selfhost
```

CI publishes the last chain log to `ci-last.log` (and `ci-diff.log` when
B and C differ), so the outcome can be read from the repository without
opening the Actions tab.

## Next: Puppy Seed on NAS

The single translation unit is currently ~66 KiB; the NAS byte pipeline
has a 64 KiB intermediate-text buffer per stage, so Seed needs either a
slightly smaller TU (drop unused helpers/comments) or the U1 typed
fusion path. Seed itself is written in the NAS3/NAS2/NAS1 grammar and
assembled by the existing G0/Unified-NAS chain.
