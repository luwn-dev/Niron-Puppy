# G0 to GCC 4.0.4 on Linux x86-64

[Empty-root build through Core and the first TinyCC image](LITE.md)

Puppy reaches a **hosted C compiler** on Debian 13 amd64. The 220-byte
Puppy G0 starts a chain through Unified NAS, Rung, Pilot, Core and the
Puppy TinyCC bridge. The resulting TinyCC builds GNU binutils 2.40 and
the C front end of GCC 4.0.4. GCC rebuilds itself twice, builds static
musl 1.2.5 and compiles Puppy Core again.

This is a historical C toolchain for bootstrap research. The host still
provides the OS, dynamic loader, glibc runtime and development files,
shell, build tools and utilities. The last two test programs run without
dynamic libraries. The overall bootstrap still needs the host.

## From a trusted checkout

Use a native Linux x86-64 machine with glibc, development headers,
startup objects under /usr/lib/x86_64-linux-gnu, Bash, GNU Make,
standard Unix and GNU text and file utilities, awk, sed, Perl, tar, xz,
gzip and bzip2. The tested host has /lib64/ld-linux-x86-64.so.2.
Use a writable executable filesystem, simple paths without spaces, and
allow at least 1 GiB for working files. The tested build occupied about
760 MiB. Keep previous outputs separate. No installation or root is needed.

Materialize G0 as described in the [README](../README.md). Acquire these
sources once. The example uses curl and git for acquisition only.

```sh
mkdir -p build/sources
git clone --branch release_0_9_27 --depth 1 https://github.com/TinyCC/tinycc.git build/sources/tinycc
(
  set -e
  cd build/sources
  curl -fLO https://ftp.gnu.org/gnu/binutils/binutils-2.40.tar.xz
  curl -fLO https://ftp.gnu.org/gnu/gcc/gcc-4.0.4/gcc-core-4.0.4.tar.bz2
  curl -fL https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.5.orig.tar.gz -o musl-1.2.5.tar.gz
)
```

The following command needs no network. Use a new output directory.
PUPPY_JOBS defaults to 4. The examples below use 6 parallel make jobs.

```sh
PUPPY_JOBS=6 bash scripts/to-gcc.sh build/g0 build/sources/tinycc build/sources build/out
build/out/toolchain/gcc -dumpversion
build/out/toolchain/gcc -O2 tests/libc.c -o build/hello
build/hello
build/out/musl/static-cc -O2 tests/libc.c -o build/hello-static
build/hello-static
```

Expect 4.0.4 and two lines of `Puppy 42`. Keep the output tree in
place. The GCC launcher selects the local compiler, local assembler
and linker, and the system multiarch headers and startup files.
The static launcher is for compiling and linking programs in one step.
It points at the generated GCC directory and supplies the musl headers,
startup objects and archive explicitly. These research executables
use fixed addresses. Use only trusted source inputs.

## Individual entry points

Each command can also run separately from the Puppy root. Substitute
the corresponding previous output paths as necessary.

```sh
s=build/sources
sh scripts/tinycc.sh build/g0 "$s/tinycc" build/tcc
bash scripts/gcc.sh build/tcc "$s/binutils-2.40.tar.xz" "$s/gcc-core-4.0.4.tar.bz2" build/gnu
bash scripts/musl.sh build/gnu "$s/musl-1.2.5.tar.gz" build/libc
```

| Product | How to use it |
| --- | --- |
| [G0 and NAS](PROFILES.md) | stdin to stdout filters, including all five Unified modes |
| [Core](NATIVE.md) | `build/tcc/native/core-d -o build/demo tests/core/arith.c` |
| Preprocessor | `build/tcc/native/pp tests/core/arith.c` |
| AMD64 translator and image writer | Read one preprocessed unit, then assembly via stdin. See [TinyCC scope](TINYCC.md) |
| TinyCC | `build/tcc/tcc -run tests/libc.c` |
| GNU binutils | `build/gnu/bin/readelf -l build/libc/sample` |
| GCC | `build/gnu/gcc -O2 tests/libc.c -o build/demo-gcc` |
| Static musl | `build/libc/static-cc tests/libc.c -o build/demo-musl` |

## Build details

1. [TinyCC](TINYCC.md) starts with Puppy-generated AMD64 code and an ELF
   writer for that exact input dialect. The first ELF uses system glibc.
   TinyCC B/C/D reproduce the compiler, object file and runtime archive.
2. [The binutils step](../scripts/binutils.sh) builds gas, ld and binary
   utilities with that TinyCC. TinyCC -ar creates the indexed archives.
   The GNU tools are copied into the private bin directory. The old
   binutils 2.30 trial failed to link against the host's .relr.dyn sections.
3. [The GCC step](../scripts/gcc.sh) verifies and extracts gcc-core.
   The private i386 backend copy gets an explicit extern declaration for
   an incomplete array and uses glibc's ucontext_t in linux-unwind.h.
   The supplied archive is untouched. C only, single thread model, no
   multilib or shared libgcc. Each stage uses a fresh configure and
   all-gcc build. The driver deliberately controls A, B and C itself.
   Stage A uses TinyCC, B uses A, C uses B. The script checks which
   assembler and linker configure actually selected. It disables libgcc
   debug paths to keep directories out of the archive.
4. [The musl step](../scripts/musl.sh) builds a static target sysroot
   with stage C and the generated binutils. The test program uses memory
   allocation, sorting, formatting and stdio. readelf checks that it has
   no interpreter or dynamic segment.
5. [The final check](../tests/roundtrip.sh) compiles Core with GCC and
   musl at -O2. That static compiler regenerates Core D, pp, emit and
   image. The regenerated writer reproduces TinyCC A from the same
   assembly. All five outputs must be byte-identical to their originals.

The command search path is limited during the GNU builds. It excludes
installed C compilers, system binutils and system cpp. This is a practical
dependency check. It does not isolate absolute paths or certify a minimal
trust base. Configure logs, private source copies and previous stages are
kept for inspection. No upstream compiler implementation is vendored.

## Results and limitations

GCC B and C matched for the following files and for crtbegin.o, crtend.o,
crtbeginS.o and crtendS.o. Repeated builds in different directories on the
same Debian host matched. The files are under toolchain/c/gcc.

| Output | SHA-256 |
| --- | --- |
| xgcc | `187c999885b21b102c42852278ff61c50ee1deddb4fded9b63b64fe599d8abad` |
| cc1 | `38451da7c751bfcc6dab21fbaf6939c27513fff3e56c2236c24ef633c08f3b28` |
| cpp | `935288c4a3f8037ad7df9eb40ce36d26f9b294d39c9a4fc55215f913ce506004` |
| collect2 | `c0455f94f6d9ff96a93c15426d7d826bd70cf76bbf3b3745d614c22e18396634` |
| libgcc.a | `0b7b81bb83aab1a2dbf9bc321381297d47b3abec90ce475927ceb2f2ae7f8549` |

[Compiler tests](../tests/gcc.sh) cover all three stages at -O0 and -O2,
malformed input and both directions of a TinyCC/GCC call using a two-long
record and integer varargs. The full GNU, TinyCC and musl test suites
have not been run. No other host or modern C++ GCC release is claimed.

**Known mixed ABI failure.** Replacing the second long with double in
that record exposed an interoperability failure. Both same-compiler
pairs returned 42. The GCC caller and TinyCC callee returned 12. The
reverse pair terminated with SIGSEGV. The optional reproducer below
disables core dumps and intentionally returns failure on a mismatch.
Avoid mixing those object interfaces. The compiler builds do not rely
on that interface.

```sh
sh tests/mixed-abi.sh build/out/toolchain build/out/tinycc
```

See [source provenance](../THIRD_PARTY.md) and [next work](ROADMAP_TO_GCC.md).
