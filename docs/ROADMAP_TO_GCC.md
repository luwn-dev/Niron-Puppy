# After the first hosted GCC

The [Linux x86-64 build](GCC.md) reaches GCC 4.0.4, matching B/C
compiler outputs, static musl and a byte comparison back to Puppy.
The [C dialect plan](DIALECT_C90_C99LITE.md) still targets freestanding
C90 and selected C99 features. C11 _Static_assert is separate.

## 1. Complete the Linux bootstrap

- Rebuild from a minimal root with no host compiler or binutils files.
  Inventory the exact files and programs read by configure and make.
  Reproduce on a second machine and record any differences.
- Remove the early glibc dependency. The first TinyCC still requires
  a dynamic loader and libc. Bring up a source-built runtime before
  that step and rebuild the hosted tools against it. Include the
  shell, archivers, make, awk and other utilities in the inventory.
- Track the mixed ABI reproducer and expand testing with upstream
  regressions. Independently validate the bootstrap on another host.
  Add a C++-capable GCC transition with separately pinned dependencies.
- For comparison with [stage0-posix](https://github.com/oriansj/stage0-posix)
  and [live-bootstrap](https://github.com/fosslinux/live-bootstrap),
  publish the exact start and end points, external binaries, kernel
  assumptions, source archives, offline procedure and test results.
  A working historical GCC alone does not establish parity.
- Keep useful tools independently invocable. Give each a documented
  grammar, examples, limits, negative tests, license inventory and stable
  exit statuses before advertising it as a standalone release.

## 2. Bring up other platforms

Prioritize Linux AArch64 to reuse the Linux process model, then evaluate
Windows x64 with PE, LLP64 and its own calling convention. Separate host
and target tests. U1's ability to encode RET for another architecture is
only an encoding test. Require native execution, self-builds and negative
tests for each supported host. Keep Linux x86-64 as the control.

## 3. Reduce size after portability

Keep [Unified NAS and the standalone filters](PROFILES.md). Measure
trusted executable bytes, total shipped bytes, generated code, source
size, peak memory, bytes read and written, elapsed time and number of
required transformations separately. Count decoders, tables and any
new mandatory converters. Do not count repeated audit builds as extra
languages in the default path.

Compare candidates on identical workloads and contracts. Start with
Pilot and Core A padding, repeated encoder forms and fixed reservations.
For Unified NAS, compare dispatch and table encodings against its current
3,536 bytes with a byte breakdown and differential tests. Keep the
reference implementation for inspection. Claim a minimum only for
an explicitly bounded search with a checked lower bound.
