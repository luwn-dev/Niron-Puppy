# Roadmap: Puppy Core v1.0.0 -> Puppy Seed -> Extended/Bridge -> TCC -> GCC

State: Puppy Core is self-hosting (fixpoint sha256 635b7a46..., tag v1.0.0).
The single TU is 62969 B, fitting the 65536 B NAS stage buffer.

## Phase 1 — Puppy Seed (next)

A minimal C compiler written in the NAS3/NAS2/NAS1 grammar, assembled by the
G0 / Unified-NAS chain with no cc on the machine.

Acceptance:
- `sh scripts/puppy-chain.sh seed` builds Seed from NAS text via
  G0 -> Unified NAS and runs it on `build/puppy-core-single.c`;
- Seed's output behaves like `build/puppy-core` (compiles exit42 -> exit 42;
  then the whole TU);
- Seed source stays under the 64 KiB per-stage NAS buffer.

Scope of Seed (minimum viable): lexer, symbol/label tables, expressions,
if/while/for/return, calls up to 6 args, globals + BSS, fixups, ELF64 emit
(already copied from Core). Can be an intentional subset of Core's grammar.

## Phase 2 — Puppy Extended / Bridge

Extend the language until it can compile a small C compiler + libc pieces:
preprocessor (#include/#define/conditional), switch/goto, compound
assignment, postfix ++/--, function pointers, struct/array initializers,
variadic declarations, size_t/ptrdiff_t, basic headers.

Goal: compile a real C codebase (TinyCC sources).

## Phase 3 — TCC

Bootstrap TinyCC with Extended/Bridge (stage A -> B -> C fixpoint), then use
TCC to build a normal POSIX userland toolchain.

## Phase 4 — GCC

Use the TCC-built toolchain (plus binutils) to configure and build GCC;
compare resulting compiler binaries for reproducibility.

## Experimental tracks

- G0-buffered profile (~300-340 B) as a separate seed variant.
- Puppy NAS4 prelude: lea/push/pop/movzx/movsx/shift cl/setcc/imul/div/idiv/
  inc/dec/widened ld-st/rep movsb/indirect call-jmp (see GENESIS_PROPOSALS.md).
- U1 typed fusion (`vendor/genesis/fusion/typed`) for TUs larger than 64 KiB
  without enlarging NAS.
- CI publishes results to `ci-last.log` / `ci-diff.log` for offline reading.
