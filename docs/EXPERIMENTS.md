# Experiments and Puppy-owned extensions

Everything marked experimental lives outside `vendor/genesis/` (pinned
snapshot `92e2b2c3`) and is clearly labelled EP in code or docs. The goal is
one working 1.0.0 chain first; optimisation follows with numbers.

## Status legend

- **done** — implemented and covered by the automated chain
  (`sh scripts/puppy-chain.sh all`).
- **exp** — implemented but may change without notice.
- **plan** — proposed only, see `docs/GENESIS_PROPOSALS.md`.

## Puppy Core extensions (EXP)

| Extension | Status | Why | Canonical fallback |
|---|---|---|---|
| `(type)expr` casts | exp | Core sources are full of casts; required for self-compilation | none (Seed must accept them) |
| Struct/union assignment via `rep movsb` | exp | `nm[i] = t->mem[i];` in `type.c` | copy field by field |
| `extern` declarations without storage | exp | header declarations and definitions share one concatenated TU | split TUs |
| Bare `enum { … };` / `struct T { … };` | exp | no-preprocessor single TU | name a declarator |
| `puppy_syscall(n,a,b,c)` builtin | exp | keeps the compiler freestanding without libc | inline syscall asm (not available yet) |
| Fixed-base ELF (`0x400000`), non-PIE | exp | documented seed-profile exception; PIE is a later milestone | PIE output |

## Genesis-side proposals (not applied, vendor stays pinned)

| Idea | Status | Note |
|---|---|---|
| G0-buffered seed (~300–340 B) | plan | 4 KiB read/write buffers, same grammar and exit codes; 20–100× fewer syscalls |
| G0 222-byte hex-lf profile | exp (upstream) | exists in `vendor/genesis/genesis/seed/experimental/` |
| Puppy NAS4 prelude (`lea`, `push/pop`, `movzx/movsx`, shifts, `setcc`, `imul`, `div`, 8/16/32-bit `ld/st`, `rep movsb`, indirect call) | plan | expand to NAS3-accepted lines or a tiny Puppy-owned stage; vendor untouched |
| U1 (`fusion/typed`) as the > 64 KiB path | plan | document in `chain.md` before extending Unified |

## Automation

`scripts/puppy-chain.sh` is the single entry point used by CI
(`.github/workflows/puppy-core.yml`):

| Stage | Command | Checks |
|---|---|---|
| build | `sh scripts/puppy-chain.sh build` | cc compiles the nine Core sources + runtime asm |
| test | `sh scripts/puppy-chain.sh test` | `exit42`, `arith` exit 42; `negative/bad` exits 2 and writes nothing |
| single | `sh scripts/puppy-chain.sh single` | concatenated TU compiles with cc and still produces a working binary |
| chain | `sh scripts/puppy-chain.sh chain` | G0 and Unified NAS self-reproduce byte-for-byte |
| all | `sh scripts/puppy-chain.sh all` | the four stages above, in order |
