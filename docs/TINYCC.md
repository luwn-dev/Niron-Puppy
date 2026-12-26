# Building TinyCC 0.9.27 from Puppy

This Linux x86-64 experiment reaches a self-reproducing **hosted** TinyCC.
The first C compiler in the chain is built from G0. The first TinyCC
uses the system assembler, linker and C runtime. GCC and its preprocessor
are only used in a separate optional comparison.

## Reproduce

Use the Puppy repository root and a clean source checkout from
[TinyCC release_0_9_27](https://github.com/TinyCC/tinycc/tree/release_0_9_27).
The driver accepts an externally materialized, trusted Genesis G0. See
[the native path](NATIVE.md) for the initial trust boundary.

```sh
git clone --branch release_0_9_27 --depth 1 https://github.com/TinyCC/tinycc.git ../tinycc-0.9.27
sh scripts/tinycc.sh /absolute/path/to/g0 ../tinycc-0.9.27 out-tinycc
out-tinycc/tcc -v
out-tinycc/tcc -run out-tinycc/tests/hello.c
out-tinycc/tcc out-tinycc/tests/hello.c -o out-tinycc/hello
out-tinycc/hello
```

Supply a new output directory on each run. After source acquisition no
network is needed. The script copies 36 files into the output directory,
checks [their SHA-256 values](../bridge/tinycc/sources.sha256) before use
and generates config.h beside them. It does not modify the source checkout.
Keep the tree together. The tcc driver passes the runtime and include
directory to the compiler with -B. The -ar and -print-search-dirs
commands run directly, so the latter lists upstream default paths. The upstream inputs and products
retain their original licenses. See [provenance](../THIRD_PARTY.md).

**Tested host:** Debian 13, Linux x86-64, GNU binutils, glibc development
files, loader /lib64/ld-linux-x86-64.so.2 and multiarch directory
/usr/lib/x86_64-linux-gnu. The driver accepts PUPPY_CRT for the initial
link. The tested search triplet remains x86_64-linux-gnu. Shell utilities
are sh, dirname, mkdir, cp, chmod, cmp, cat, dd, wc, grep and sha256sum.
Use a trusted checkout and a working directory that allows local execution.

## What runs

1. [Native Core](NATIVE.md) builds G0 → NAS → Rung → Pilot → Core A–D and
   the Puppy preprocessor. Core D compiles [emit.c](../bridge/tinycc/emit.c).
2. Puppy pp processes the pinned single-source tcc.c build using the
   [host profile](../bridge/tinycc/host.h). Its declarations cover the
   necessary Linux ABI. Empty include sentinels keep host headers out
   of this compilation. The TinyCC runtime headers are separate.
3. Puppy emits AMD64 assembly. GNU as and ld produce tcc-a using glibc
   startup objects, libc, libm and libdl. This stage uses a fixed-base
   executable. The external tools, loader and libraries are trusted inputs.
4. TinyCC A builds the upstream runtime sources, archives them with its
   own -ar and compiles and links stage B. B builds C and C builds D by
   the same procedure. The script requires byte equality of the compiler,
   compiler object and runtime archive across all three rebuilds.
5. [Acceptance tests](../tests/tinycc.sh) check working programs in -run
   and executable modes, separate compilation and archive linking, invalid
   input, emitter errors, stdio, the upstream VLA and ABI
   tests and matching tcctest output in both modes. The driver is installed
   only after these checks succeed.

## Independent comparison

```sh
sh tests/tinycc-audit.sh out-tinycc
```

The optional audit uses GCC 14.2 separately to build the emitter, preprocess
the upstream source and compare emitted assembly. It compares all 792
tcctest output lines and all 22 results from a GCC-built ABI caller linked
to the generated libtcc. The upstream tcctest prints PATH, so both comparison
runs set it to the same constant. Both compilers print the upstream
`asmbool: failed` string for the comparison of 1 and 2. That line is
retained in the byte comparison. The complete upstream make test suite
has not been run.

Two clean runs with different directory names produced these same hashes
on the tested host. These are measurements, not cross-platform guarantees.

| Output | SHA-256 |
| --- | --- |
| tcc | `d07bae91c6eacda300e8e224f68c1e40d9b1cb50f142305eaa601a5377074a39` |
| tcc.o | `5150a27c3b120c10bc6db01c754ab26589584be0022f750d0218f5b7c1b09786` |
| libtcc1.a | `9ca85b22fb44cb44f8931b2fc7b4c739af4bce51b7a6c430e9748a8769edb723` |

## Scope

The emitter is a specialized translator for this pinned program. It
implements declarators, function pointers, arrays, static initialization,
anonymous records, selected bitfields, integer and floating-point
expressions, calls and variadic prologues used here. It assumes this
source's record layouts, argument classes, byte VLA and control flow.
It does not check all C constraints. It is not a general SysV ABI or
ISO C implementation. Do not feed untrusted inputs to the bridge.
The translator returns 0 on success, 1 for I/O errors, 2 for invalid or
unsupported syntax and 3 for exceeded budgets. Assembly is buffered
until parsing completes. The input limit is just under 2 MiB, with up to 399,998 tokens and separate
16 MiB arenas for the permanent pool, temporary nodes and generated text.
The pinned source and tests exercise one target and one configuration.
GCC bootstrap and eliminating the host assembler, linker and libc remain open.
