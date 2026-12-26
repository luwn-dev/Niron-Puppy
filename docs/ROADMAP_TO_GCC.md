# From Puppy Core to GCC

## Reproduced on Linux x86-64

[Native bootstrap](NATIVE.md) reaches Core B/C/D equality and a
self-reproduced preprocessor. The fast development route and independent
route converge. The [dialect plan](DIALECT_C90_C99LITE.md) still applies.
Core targets freestanding C90. Extended adds required C99 features
selectively. C11 _Static_assert is a separate extension. Strict host syntax
checks of the sources do not certify the language accepted by Puppy.

## Next acceptance gates

1. **Preprocessor.** Use TinyCC release_0_9_27 as a compatibility probe.
   Its [header](https://github.com/TinyCC/tinycc/blob/release_0_9_27/tcc.h)
   needs config.h and hosted headers. Add include paths, integer conditions,
   #elif, full macro rescanning, # and ##. Compare preprocessed token
   streams on original fixtures. Keep third-party sources outside Puppy.
2. **C and ABI.** Add parenthesized declarators, indirect calls, aggregate
   initialization, variadic arguments, stack arguments and floating point.
   Test calling conventions against a host compiler in both directions.
   Expand the constant-expression evaluator beyond literal/enum cases.
3. **Runtime and linking.** Establish headers, allocation, file APIs,
   startup, ELF relocations and a measured dependency list. First link
   and execute a multi-file application without the host compiler.
4. **TinyCC.** Pin the source commit, generated configuration, dependencies
   and target. Record every unsupported feature. Build the compiler,
   run its tests and require two matching rebuilds. Preserve upstream
   licensing and keep any adaptation patches explicit.
5. **GCC.** Select historical C-buildable versions and compatible binutils,
   libc and build utilities from measured prerequisites. Document the
   transition to a C++-capable compiler before selecting a modern GCC.
   Compare successive stages and run target tests before reporting success.

No TinyCC or GCC build is claimed. No TinyCC implementation is vendored.
