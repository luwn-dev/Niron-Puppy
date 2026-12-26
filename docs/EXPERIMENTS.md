# Puppy experiments

The imported Genesis snapshot remains pinned. See [measurements](PROFILES.md)
for the strict 220-byte default, the 242-byte reference and the ARM candidate.
[Size experiments](GENESIS_PROPOSALS.md) cover ELF file padding and NAS.
Fast already implements buffered input. No separate NAS4 stage is planned.

## Puppy Core extensions (EXP)

| Extension | Status | Why | Canonical fallback |
|---|---|---|---|
| `(type)expr` casts | exp | Core sources are full of casts; required for self-compilation | none (Seed must accept them) |
| Struct/union assignment via `rep movsb` | exp | `nm[i] = t->mem[i];` in `type.c` | copy field by field |
| `extern` declarations without storage | exp | header declarations and definitions share one concatenated TU | split TUs |
| Bare `enum { … };` / `struct T { … };` | exp | no-preprocessor single TU | name a declarator |
| `puppy_syscall(n,a,b,c)` builtin | exp | keeps the compiler freestanding without libc | inline syscall asm (not available yet) |
| Fixed-base ELF (`0x400000`), non-PIE | exp | documented seed-profile exception; PIE is a later milestone | PIE output |

## Automation

Run `sh scripts/puppy-chain.sh all` for the developer build, core tests,
single translation unit, G0 and Unified reproduction, seed examples,
self-host check and independent native build. See [native](NATIVE.md)
and [GCC](GCC.md) for standalone entry points and limitations.
