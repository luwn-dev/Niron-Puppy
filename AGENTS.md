# Niron-Puppy agent rules

Goal: independent efficient native bootstrap to GCC, with audited minimal seed, own C compiler and reproducible transition between stages. Do not copy stage0 implementations or claim unmeasured superiority. Do not change other repositories.

- Canonical pinned Genesis is `vendor/genesis/`; do not edit imported objects silently. Preserve source/image pairs, upstream licenses, version pins and provenance. The SDO reference snapshot is optional and its local rules apply to that snapshot only.
- New stages use checked bounded arenas, explicit limits and documented exits (0 success, 1 I/O, 2 invalid/unsupported, 3 limit). Do not retroactively change imported contracts. Early tools no heap, deterministic outputs; later hosted C programs may use pointers/heap. No LLVM/Cranelift or external compiler in trusted bootstrap after the initial seed. Independent development/audit tools permitted.
- Never equate arbitrary C output with SDO safe-subset. Proof certificates may describe only actually checked properties. No mandatory Crystal/SDO dependency.
- Use Linux SysV/AAPCS64 LP64 and Windows x64 LLP64; reject unsupported semantics, never silently ignore GNU constructs. Default userland PIE/ASLR when supported, fixed-base seed opt-in exceptions.
- Build the minimal self-compiling C subset before adding compatibility. Require same-target stage B/C byte equality, negative tests, ABI and differential checks; distinguish emulation and native results. Avoid unbounded input or silently partial executable output.
- Local smoke: see README. Run upstream tests from their respective vendor roots. Do not claim tests not run. Do not commit generated binaries unless canonical audited seed images explicitly require it.
