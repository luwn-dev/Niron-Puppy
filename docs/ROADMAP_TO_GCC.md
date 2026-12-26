# From Puppy Core to GCC

## Reproduced on Linux x86-64

The [native path](NATIVE.md) reaches identical Core B/C/D images and a
self-reproduced preprocessor. The [dialect plan](DIALECT_C90_C99LITE.md)
keeps freestanding C90 as the Core target with selected C99 features
for downstream sources. C11 _Static_assert is a separate extension.

The [hosted path](TINYCC.md) builds TinyCC 0.9.27 from pinned source with
a dedicated Puppy translator. TinyCC B/C/D match for the compiler, object
and runtime archive. The initial TinyCC uses GNU as, ld and the system
C runtime. The measured result covers one Linux amd64 configuration.
GCC is currently used only for independent comparisons and development.

## Remaining milestones

1. **TinyCC coverage.** Expand from the current ABI, VLA and tcctest
   checks to upstream regression and multi-file tests. Reproduce in a
   second clean system. Track every difference against a reference build.
2. **First link.** Replace external assembly and linking for TinyCC A.
   Test instruction encoding, ELF relocations, startup and imports
   independently. Require the same B/C/D result before retiring the
   reference path.
3. **Runtime.** Pin the headers, C library, startup objects and loader.
   Rebuild them from source in an isolated sysroot and inventory every
   tool needed for configure, generation and builds.
4. **Toolchain.** Probe historical C-buildable GCC and compatible
   binutils with the generated TinyCC. Pin versions based on observed
   requirements. Close language, ABI and utility gaps with individual
   regression tests.
5. **GCC.** Build and compare consecutive stages, run target tests and
   document remaining host dependencies. Verify the transition to a
   C++-capable toolchain before attempting a modern GCC.
