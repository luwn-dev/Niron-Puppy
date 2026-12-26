# Puppy Core — freestanding C subset compiler

[Native bootstrap and limitations](NATIVE.md) · [Dialect goals](DIALECT_C90_C99LITE.md)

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
  each, macro/reloc 64 KiB, output 8 MiB; 1024 symbols, 512 locals,
  32768 fixups, 32768 labels, 256 tags/typedefs, 512 enum constants.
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

## Selected supported constructs

- Types: `void`, `char`/`short`/`int`/`long` with `signed`/`unsigned`,
  pointers, arrays of known size, `struct`/`union` (tagged), `enum`, `typedef`.
- Declarations: globals with constant initializers (integers, `char *s = "..."`),
  function prototypes and definitions, locals with scalar initializers,
  `static`/`extern`/`const`/`register`/`inline` accepted and ignored.
- Statements: block, `if`/`else`, `while`, `for`, `do while`, `switch` (literal and enum cases), `goto`, `return`,
  `break`, `continue`, expression statements.
- Expressions: full integer priority (assignment, `?:`, `||`, `&&`, bitwise,
  equality, relational, shifts, `+ - * / %`), unary `- + ! ~ * & ++ --`
  (prefix and selected postfix lvalues), compound updates, `sizeof(type)`, `sizeof(expression)`, casts, calls (up to 6 args), subscript, `.`/`->`,
  string and character literals, integer literals (decimal/octal/hex).
- Builtin: `long puppy_syscall(long n, long a, long b, long c)` lowered to
  `syscall` with the Linux register order.

See the [remaining work](ROADMAP_TO_GCC.md) before targeting hosted C sources.
