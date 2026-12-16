# Source seed S0 — first restricted native Niron frontend

Experimental Linux x86-64 host, 797-byte ELF. Canonical HEX and NAS0
(75 symbolic relative fixups); independent .S audit. SHA-256
`7c75773f7007edc075fdf52e3d6d843bab4177c59e17e025ffbcbf1981135a4c`.
24 KiB fixed frame (4097 input bytes including one overflow probe;
remaining bytes staged output) plus at most 24 bytes nested return
addresses. No heap, recursion, libc, external compiler or dynamic runtime.
OS initial stack/loader memory excluded.

The accepted source is a deliberately small, closed, pure 1D subset
consistent with the existing proposed flow/yield syntax:

```niron
flow main() -> u64 pure {
    yield 19 + 23;
}
```

Grammar (all tokens case-sensitive, ASCII whitespace and // line comments
allowed between tokens; keywords have identifier boundaries):

```
program = "flow" "main" "(" ")" "->" "u64" "pure" "{"
          "yield" expression ";" "}" EOF
expression = decimal { ("+" | "-") decimal }
decimal = digit { digit }
```

Unsigned decimal literals must fit u64 (overflow rejected); the operators
are left-associative and wrap modulo 2^64. No variables, loops, arbitrary
memory, effects, raw machine instructions or other types accepted. Unknown
syntax fails closed. Source length <=4096 bytes; this is a seed resource
budget, not a future language limit. Output is D1's existing binary IR
with a zero explicit operand-spill budget: every evaluation uses at most
two live operand slots. No runtime type/proof metadata. Compiler-side
native registers/pointers are inside the trusted boundary, not safe
language values. This is not a full 4D ownership verifier, integrated
1D–8D compiler, or a proof of the complete application's memory budget.

Materialize S0 with existing G0:
```sh
./g0 < frontend/seed/x86_64-linux.hex > s0
chmod +x s0
./s0 x < examples/source42.nir > example.ir
sh frontend/seed/compile.sh x ./g0 examples/source42.nir app
./app
echo $?
```
The program exits 42. The Linux exit code observes only the low 8 bits of
the result; the D1 u64 result is not truncated during evaluation.
Target `a` cross-generates an AArch64 Linux executable; it is not an ARM
frontend host. S0 accepts exactly one target argument. Exit 0/1/2/3:
success/I/O/invalid/limit. Syntax/budget rejection publishes no IR, and
the shell driver preserves an existing executable on stage failure.
Default SIGPIPE may terminate instead of exit 1. Inputs must be immutable
during compilation. The driver requires POSIX shell and file utilities
plus the pinned native stages, not Python, GNU as, C, Rust, LLVM or a
system linker.

S0 → D1 → E0 → P2/P1/L1/L0 → B0 → streaming ELF.
Native images total 9550 B excluding G0, shell, OS and working memory.
S0 emits an exact source-derived D1 stream; D1 checks every operation again.
Native test: `python3 tests/test_source_seed.py --output /tmp/source-audit`.
1,000 deterministic source/IR oracle checks (both selectors), bounds,
overflow, invalid token cases, exact canonical bytes via G0/NAS0 and
GNU as, native x64 execution, repeatable compile, preservation on failure.
CI transfers the generated ARM64 program for native execution.

Next: define a versioned unified typed IR, symbol table and finite
local-variable domains, then bounded control flow and verified resource
joins. Extend the restricted parser until it can express a replacement
frontend/compiler in Niron itself. Do not equate this example with
self-hosting or claim that all compiler layers are written in Niron.

## Experimental fused source-to-ELF path

The independent fused candidate reuses its own immutable 120-byte ELF header, patches entry/ISA/segment sizes and explicitly clears DF. Local GNU as/objcopy builds measured 1075 -> 884 bytes (-191 B, 17.77%); SHA-256 `4a2c985ac66883682b058d36c5f3b5486bedaf84e115102bb66cfb25ed4831da`. No source grammar or output ELF change. It remains separate from the S0 → D1 → Crystal path; not yet a NAS0-native self-hosted compiler.

The local x64 audit compared 3,592 cases against the prior executable and an independent Python grammar/ELF oracle: exact 137/144-byte outputs, all 256 bytes in five contexts for both targets, literal overflow, EOF, limits 4096/4097 and 1 MiB, actual fragmented input, /dev/full, native x64 execution. ARM output bytes checked locally; native ARM execution belongs to CI. Ptrace syscall injection was blocked by the local runtime, so injected EINTR/short-write tests are available but not claimed passed. 

```sh
python3 tests/test_fused_seed.py --hex frontend/seed/fused-x86_64-linux.hex
# optional on supported hosts: --baseline /path/to/old-fused --inject
```

No aliases or bark grammar extensions in this optimization; define and test them independently against the typed source contract. Canonical HEX is audited by GNU as; a native NAS0 recipe remains a separate acceptance task.

### Independent keyword profile (experimental)

`fused-keywords-x86_64-linux.S` and its HEX preserve the 884-byte minimal profile separately. The extended image is 1069 B (SHA-256 `83fadf9489bd3e896d4dffe54da6e1ee860fa086fcf49672ad37868caf2f92a5`), six bytes smaller than the original 1075 B baseline. Use `yield` in canonical examples. In this **closed u64 seed only**, `yield/next/rtrn/cnt/count` set the expression result; `bark;` returns zero at start or the accumulator after an expression, `bark N;` returns the explicit decimal u64. No further expression or statement after bark. The full language design distinguishes `bark` (early flow return) from `break` (exit the innermost loop); `break` is not implemented in the closed seed. Counter semantics in the full language remain open. S0 and the original grammar remain independent.

Local: 4,164 exact oracle cases (3,594 minimal-profile cases and 570 additional cases), native x64 execution, boundary/fragmented pipe and /dev/full. No native ARM execution of this new profile locally or injected I/O due ptrace restriction. Run:

```sh
python3 tests/test_fused_seed.py --source frontend/seed/fused-keywords-x86_64-linux.S --hex frontend/seed/fused-keywords-x86_64-linux.hex --keywords
```

The separate [typed frontend](../typed/README.md) now supports single-initialization local u64 declarations via a versioned typed IR. S0 and both fused profiles remain unchanged.
