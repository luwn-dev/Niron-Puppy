# From hosted GCC to a self-contained bootstrap

## Verified baseline

Linux x86-64 on Debian 13. The [220-byte G0](../bootstrap/g0.S) decodes
Unified NAS. Rung builds Pilot, which compiles the C sources of Core.
Core builds the separate preprocessor and two TinyCC bridge tools.
The hosted path reaches TinyCC 0.9.27, binutils 2.40, GCC 4.0.4 for C,
musl 1.2.5 and a static Core. The [round trip](../tests/roundtrip.sh)
compares regenerated tools. Repeatability alone cannot exclude a compiler
that propagates the same unwanted change on every build.

## Acceptance criteria in priority order

1. **Make failures reproducible.** Run the hosted build in CI and on a
   second independently provisioned host. Compare manifests, list all
   differences and account for paths and timestamps. Fix the long/double
   structure and variadic call in [mixed-abi.sh](../tests/mixed-abi.sh).
   Test both directions. Record upstream regression passes, failures and
   skips separately. Preserve the original reproducer.
2. **Measure host dependence.** Trace every external executable, mapped
   library, header, startup object, generated input and archive. Publish
   a machine-readable allowlist and hashes per stage. Fail on extra tools
   and network access after acquisition. Separate preparation and audit
   tools from programs required to build the next stage.
3. **Remove early glibc and loader use.** Bootstrap the minimum runtime,
   startup code and static linking needed for TinyCC. Bring up libc from
   source early enough to rebuild TinyCC without system headers, crt
   objects or a dynamic interpreter. Run it in an empty root.
4. **Replace host orchestration.** Start with a small deterministic recipe
   runner for files, pipes and processes. Build only required archive,
   text, shell and make functionality. First reach Core without sh or
   utilities, then TinyCC and GCC. Gate on an offline clean-root run
   containing only declared source inputs, G0 and documented kernel /
   launch assumptions. Count every prebuilt helper including launchers.
5. **Validate independently.** Repeat with different host toolchains and
   a separately trusted compiler path. Define a diverse double compilation
   experiment with explicit assumptions and matched source/target semantics.
   Keep the routine byte comparison as a regression check.
6. **Extend the useful endpoint.** Pin a C++ bootstrap transition, dependencies
   and a maintained GCC version. Build and test a practical package set.
   Document each standalone tool with examples, limits, negative tests,
   license provenance and stable exit codes.
7. **Port after the Linux baseline.** Native Linux AArch64 first, then
   RISC-V and Windows x64. Distinguish emulated tests, cross-encoding
   and native end-to-end builds. Require same-target repeatability.
8. **Optimize after portability.** Start with [ELF file padding](GENESIS_PROPOSALS.md),
   then measure Unified improvements. Keep one public implementation per
   contract unless a distinct workload has a large repeatable advantage.
   Retire compatibility copies after migrating their callers. Preserve pins.

## Comparing projects

[stage0-posix](https://github.com/oriansj/stage0-posix) supplies early tools
for several architectures. [live-bootstrap](https://github.com/fosslinux/live-bootstrap)
covers the wider system build. Benchmark the stages separately. Pin exact
commits, ISA, kernel, host setup, inputs, target compiler and test corpus.
Record all initial executable bytes, external dependencies, source volume,
manual steps, median wall time, peak memory, disk use, matching outputs and
test coverage. Count a second binary seed if the chosen launch path uses one.
Publish the commands, raw results and failures before claiming any advantage.
The size of one G0 file cannot establish an end-to-end lead.
