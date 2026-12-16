# Puppy Core — freestanding C subset compiler (v0.1)

Apache-2.0 (Niron-Puppy). Puppy Core is the self-hosting compiler that Puppy
Seed will build. It compiles a defined C subset directly to a static ELF64
executable for Linux x86-64 (SysV AMD64 ABI), without libc, without an
external assembler or linker, and without a heap: every allocation goes
through fixed arenas.

## Status

- Development profile: build with the system C compiler, run the two dev
tests (`exit42`, `arith`); both must exit 42.
- Bootstrap profile: `scripts/concat-core.sh` produces one translation unit
  that Puppy Seed will compile. Seed itself is the next milestone (written in
  the Genesis NAS language and assembled by the existing G0/NAS chain).
- Not implemented yet (explicitly rejected with a diagnostic): preprocessor,
  `switch`/`goto`, compound assignment, postfix `++`/`--`, function pointers,
  floating point, variadic functions, bitfields, VLA, struct assignment and
  struct/array initializers with braces, `sizeof(expression)` (only
  `sizeof(type)`), bare `struct T { ... };` declarations without a declarator,
  more than 6 call arguments, nested declarators, position-independent code.

## Source layout

| File | Role |
|---|---|
| `puppy/core/puppy.h` | shared types, contracts, enums |
| `puppy/core/arena.c` | bounded arenas, no heap |
| `puppy/core/buf.c` | checked byte buffers (code, rodata, data) |
| `puppy/core/diag.c` | `file:line:col: error: E-C-XXX: message` |
| `puppy/core/lex.c` | lexer with rewind (`lex_restore`) |
| `puppy/core/type.c` | type table, struct/union layout (LP64) |
| `puppy/core/compile.c` | declarations, expressions, x86-64 codegen, fixups |
| `puppy/core/elf.c` | ELF64 writer, two PT_LOAD segments |
| `puppy/core/main.c` | driver, arena budgets, file I/O |
| `puppy/runtime/mini.c` | freestanding mem/str/syscall helpers |
| `puppy/runtime/sys_linux_x86_64.S` | `puppy_syscall` (dev profile) |

## Contracts

- Exit codes: 0 success, 1 I/O, 2 invalid/unsupported input, 3 budget exceeded.
- Diagnostics: `E-C-SYNTAX`, `E-C-TYPE`, `E-C-MACRO`, `E-C-VLA`,
  `E-C-UNSUPPORTED`, `E-C-ABI`, `E-C-RELOC`, `E-C-LIMIT`, `E-C-IO`.
- Static budgets: input 1 MiB, tokens 1 MiB, symbols/types/strings 256 KiB
  each, macro/reloc 64 KiB, output 8 MiB; 512 symbols, 256 locals,
  4096 fixups, 4096 labels, 128 tags/typedefs, 256 enum constants.
- Output image: fixed base `0x400000`, executable is non-PIE with an entry
  stub (`call main; mov edi,eax; mov eax,60; syscall`). A documented
  fixed-base exception to the PIE/ASLR default; PIE is a later milestone.

## Build and test (development profile)

```sh
sh scripts/build-core-dev.sh
./build/puppy-core -o build/exit42 tests/core/exit42.c
./build/exit42; echo $?          # 42
sh tests/core/run.sh
sh scripts/concat-core.sh        # single TU for the Seed profile
```

## Subset supported by v0.1

- Types: `void`, `char`/`short`/`int`/`long` with `signed`/`unsigned`,
  pointers, arrays of known size, `struct`/`union` (tagged), `enum`, `typedef`.
- Declarations: globals with constant initializers (integers, `char *s = "..."`),
  function prototypes and definitions, locals with scalar initializers,
  `static`/`extern`/`const`/`register`/`inline` accepted and ignored.
- Statements: block, `if`/`else`, `while`, `for`, `do`-less loops, `return`,
  `break`, `continue`, expression statements.
- Expressions: full integer priority (assignment, `?:`, `||`, `&&`, bitwise,
  equality, relational, shifts, `+ - * / %`), unary `- + ! ~ * & ++ --`
  (prefix), `sizeof(type)`, casts, calls (up to 6 args), subscript, `.`/`->`,
  string and character literals, integer literals (decimal/hex).
- Builtin: `long puppy_syscall(long n, long a, long b, long c)` lowered to
  `syscall` with the Linux register order.

## Next milestones

1. Puppy Seed in the Genesis NAS language: compiles Core from the single
   concatenated TU; verifies `cmp` against the dev-built image hash.
2. Core self-hosting: fixpoint build (`cmp` stage B vs stage C) and
   repeatability across directories.
3. Preprocessor, `switch`/`goto`, compound assignment, function pointers,
   variadic calls, initializers, then Puppy Extended/Bridge for TCC.
