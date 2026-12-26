# Native Core bootstrap on Linux x86-64

Run from the root of a trusted checkout. Materialize the 250-byte Genesis
G0 independently and give the driver a **new** directory.

```sh
sh scripts/native-core.sh /absolute/path/to/g0 build-independent
sha256sum build-independent/core-b build-independent/core-c build-independent/core-d
build-independent/core-d -o build-independent/demo tests/core/flow.c
build-independent/demo; echo "$?"   # 42
```

The driver needs Linux x86-64, executable files, /bin/sh, dirname, mkdir,
cmp, chmod, wc, dd and cat. It uses no host assembler, linker, compiler,
Python or awk. The host still supplies the operating system, shell and
utilities. The supplied G0 is a trust input. Matching bytes across builds
do not establish source correctness, safety or absence of common bugs.

## Stages

1. G0 regenerates its own image and decodes the pinned Unified NAS.
   NAS reassembles its own NAS0 source. The driver compares both pairs.
2. NAS mode a assembles bootstrap/rung.nas3, including its ELF header.
   dd pads the 1,943-byte image to one 4,096-byte file page.
3. Rung translates bootstrap/pilot.rung into a fixed-layout Linux ELF.
   Pilot compiles the ordered Core sources into Core A. The shell reads
   lines, eliding only two exact spellings of the already included header.
   The 64 KiB NAS intermediate buffer never handles the C translation unit.
4. A compiles the same unit into B, B generates C. B and C must match.
   A uses Pilot's private layout, so equality starts at B.
5. C compiles bridge/pp.c. Preprocessing that file and compiling it
   again must reproduce the preprocessor. Its --core mode reads the original
   source files and includes puppy.h once. C compiles this result into D.
   C and D must match. See tests/native.sh for additional acceptance checks.

The original seed/cc.nas3 is a separate arithmetic experiment. The
independent path bypasses it. Tests in scripts/puppy-chain.sh all also
exercise that experiment and compare the host-assisted and native results.
That developer command additionally requires Python, a C compiler and
normal development utilities. It checks Core and pp.c with
`-std=c90 -pedantic-errors -ffreestanding -fsyntax-only`.

## Local baseline

Linux amd64, source revision 03e5b161f56b. The native run also passed with
a restricted PATH containing only the six named utilities above.

| Artifact | File bytes |
|---|---:|
| G0 | 250 |
| Unified NAS | 3,536 |
| Rung, padded | 4,096 |
| Pilot | 1,048,576 |
| Core A | 2,097,152 |
| Core B / C / D, each | 119,072 |
| Puppy pp | 28,672 |

Core B/C/D SHA-256:
`0e3093cd85a6774da95f9154597b4909b4f4eaf92090168898e4cc9461cd87c7`.
The original Core v1.0.0 hash applies only to its historical source.
The first Rung/Pilot run against the older compiler also reproduced that
historical fixpoint before the C feature changes.

## Rung source conventions

Rung translates whitespace-delimited tokens in two passes. It records
function positions first and resolves calls in the second pass. Input
and emitted code each fit in a 1 MiB region. Use the checked-in source
with trusted inputs only. There is no stack/type verifier.

- `#` starts a line comment. Decimal integers, a single character prefixed
  by an apostrophe and tokens prefixed by a double quote push values.
  String bytes end at whitespace. There is no closing quote.
- `:name` marks a function. `(` enters its 256-byte local frame, `.` returns.
  Names longer than one letter call functions. Arguments are stack values.
  Lowercase letters read local cells, uppercase read globals, and a leading
  exclamation mark stores a value. Initialize every local before reading it.
- `? ... \\ ... ;` branches on a popped condition. The else arm is optional.
  `{ condition ? body }` repeats. Arithmetic operators pop the right operand
  first. Comparison results are zero or one.
- `@`, `[`, `,` read 8, 4, 1 bytes. `!`, `]`, `~` store those widths
  from a value followed by an address. `_` discards. `$` consumes
  argument 3, argument 2, argument 1 and syscall number in source order.

## Current limits

Pilot is an internal source-specific translator. Its record layout rounds
fields to eight bytes, scalar expressions use 64-bit intermediates, casts
are partial and only integer-register calls used by Core are tested.
It does not implement a general C ABI. Fixed-base non-PIE executables and
large padded segments simplify this stage. Pilot reads less than 1 MiB,
limits its emitted code to 1 MiB and uses a bounded metadata arena.
Do not pass untrusted programs to these research tools.

The standalone preprocessor accepts trusted relative quoted includes,
object macros, up to 16 fixed parameters, argument expansion, #undef,
#ifndef, #ifdef, #else, #endif and boolean #if (0/1, defined, !, &&, ||,
parentheses). Depth is bounded at 32 for includes and macro expansion,
63 for conditionals. Input, scratch and output each have 1 MiB budgets.
It lacks general integer conditions, #elif, token pasting, stringification,
variadic macros, full rescanning and system-header search. The --core
header rule is specific to this source tree. No hosted libc is provided.
