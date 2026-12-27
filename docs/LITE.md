# Puppy Lite on Linux AMD64

The release goal is a GCC built from source without relying on installed
userland tools. An offline hosted GCC build is a separate control experiment.
Lite currently reaches Core D, the preprocessor, both bridge tools and the
first TinyCC file. **GCC still requires host tools.**

## Reproduce the boundary

On Linux x86-64 with unprivileged user and network namespaces enabled,
run from the repository root. The optional second command takes a prepared
TinyCC 0.9.27 source tree. No downloads happen inside either test.

```sh
unshare -Urn python3 tests/lite.py
unshare -Urn python3 tests/lite.py --tinycc build/sources/tinycc
unshare -Urn python3 tests/lite.py --nironcc ../Niron-CC/src/nironcc.c
```

Add `--reference build/out/tinycc` to compare each result with the
[hosted control](GCC.md). CI uses a networkless container for the harness.
GNU as and objcopy independently check lite.S against lite.hex in CI.
The jump labels and addresses in the fixed recipe target a Linux x86-64
fixed-base ELF. The raw machine-code text is a trusted input and needs
review just like the NAS image. A smaller seed does not reduce that review.

## Trust boundary

1. Outside the build, Python prepares fresh roots, checks the TinyCC source
   manifest, stages source files, header sentinels and config.h, writes
   the 220-byte G0, sets permissions, connects file descriptors, changes
   root and starts two programs. This preparation and initial launch
   remain external. The root is a dependency test for trusted sources,
   not a security sandbox.
2. Inside each fresh root the only initially executable file is G0.
   The first launch decodes bootstrap/lite.hex to Lite. Only upon success
   does the external launcher enable execution of Lite and start it.
   The 2826-byte Lite machine image is therefore an additional trusted
   HEX input. No independent compiler builds it inside this chain.
3. Lite uses a fixed process table and direct Linux system calls with an
   empty environment. It decodes Unified NAS through G0, assembles and
   pads Rung, translates Pilot, joins Core sources, builds A/B/C, runs
   the preprocessor, rebuilds D, then builds emit and image. No shell,
   dd, cat, chmod utility, compiler, host libc or dynamic loader is present
   in these roots. With the optional tcc argument it also emits TinyCC A.
4. The external harness compares Core B/C/D, repeats in another root,
   checks the ELF interpreter boundary, and compares all outputs by hash.
   This checks repeatability on one kernel. It is not DDC.

Use a fresh private directory and regular source files, LF-terminated
Core units under 131072 bytes each, with descriptors 0–2 open. Lite
rejects an existing work directory. Its two recognized header directives
are removed only on exact line matches. Status 1 denotes I/O or child
failure, 2 invalid input, 3 a limit. Discard the whole work directory
after a failed run. Never publish a partial result.

## Remaining work to reach GCC

The first TinyCC image still requests /lib64/ld-linux-x86-64.so.2,
libc.so.6 and libm.so.6. The test checks the [63 imported symbols](../bridge/tinycc/imports.txt)
and verifies that execution fails in the empty root. Imports are a
starting inventory, not evidence that all functions are used.

- Replace the dynamic startup path with source-built startup and runtime,
  static relocation and a tested ABI. Resolve or remove each reachable
  import. Keep TinyCC as a control as NironCC grows.
- Build a C library, archive tools, shell, Make and required utilities
  from source. Remove host headers, crt objects, loader and programs
  from binutils and GCC recipes. Keep extraction and patching visible.
- Require the clean-root run to build binutils, GCC stages A/B/C and
  static samples. Verify equal applicable outputs and report every
  external assumption, including source preparation and launch.

## Independent NironCC path

With the optional ncc recipe, Lite uses Core D to build NironCC from a
single supplied source, compiles a constant expression and runs its ELF.
Lite checks the child's wait status for exactly exit 42. The compiler and
program are reproduced in both roots. This path does not run TinyCC.
The HEX image grew from 2535 to 2826 bytes. No change to the G0 seed.
The next requirement is coverage of real C functions and ABI, followed by
source-built tools for the GNU chain. GCC still uses the hosted control.
