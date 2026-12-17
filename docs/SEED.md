# Puppy Seed — Phase 1

Seed is the C compiler that the G0 -> Unified NAS chain builds with no host
`cc`. It is written directly in the NAS3 grammar and must stay inside the
64 KiB per-stage NAS buffers.

## Increment 1: NAS3 lexer (done)

`seed/lex.nas3` (6863 B source, 1666 B flat) reads C-subset source on stdin and
writes a token dump on stdout, one token per line:

| Line | Meaning |
|---|---|
| `I<name>` | identifier |
| `N<decimal>` | integer literal value (decimal or `0x` hex, `u/U/l/L` suffixes dropped) |
| `P<text>` | punctuator, 1 or 2 chars, same pairing table as `puppy/core/lex.c` |
| `S<raw>` | string literal, raw source text between the quotes (escapes kept) |
| `C<raw>` | character literal, raw source text between the quotes |

Comments and whitespace are dropped. Verified equal to a reference mirror of
`puppy/core/lex.c` on `tests/core/exit42.c`, `seed/tests/lex-sample.c` and on
`puppy/core/lex.c` itself (9133 B -> 9429 B dump).

## Increment 2: mini C compiler (in progress)

`seed/cc.nas3` (7677 B source, 1920 B flat) reads C on stdin and writes a
static non-PIE ELF64 executable on stdout, mirroring the `puppy/core/elf.c`
layout: 0x100 header, RX PT_LOAD at 0x400000 (entry stub + code), second RW
PT_LOAD reserved for data/BSS, file padded to the page-aligned data offset.

Accepted unit today: `int main(void) { return <expr>; }` with decimal
literals, unary `+`/`-`, `+ - * / %` with precedence, and parentheses.
Generated code follows the Core conventions (expression -> RAX, binary ops
through RCX, `push rax`/`pop rcx` around the right operand).

```sh
sh scripts/puppy-chain.sh chain
./build/chain/nas a < seed/cc.nas3 > build/seed/cc.flat
wrap_elf build/seed/cc.flat build/seed/cc.elf
./build/seed/cc.elf < tests/core/exit42.c > build/seed/exit42.elf
chmod +x build/seed/exit42.elf && ./build/seed/exit42.elf; echo $?   # 42
```

## Conventions

- Only NAS1/NAS2/NAS3 tokens: `mov/add/sub/xor/and/or/cmp/movi/ld/st`,
  `jmp/je/jne/jl/jge/jle/ja/jb/jbe/jae`, `call`/`ret`, `syscall`, raw hex bytes.
- Buffers live on the stack below the entry `rsp`; the flat image needs no
  writable segment, so the ELF wrapper stays R+X. Note `r4` is RSP itself, so
  a routine that must survive `call`/`ret` keeps the frame base in a real
  register (`r8` in `cc.nas3`).
- `cc.nas3` keeps: `r3` src cursor, `r5` src len, `r8` src base, `r13` out
  base, `r9` code cursor, `r10` zero, `r12` one; everything else is scratch.
- Raw bytes used: `0F B6 00` movzx eax,[rax], `88 08` mov [rax],cl,
  `3C ib` cmp al,imm8, `2C ib` sub al,imm8, `B0 ib` mov al,imm8,
  `4D 85 F6` test r14,r14, `4D 6B F6/FF 0A` imul +10, `49 C1 E6/EF 04/08`
  shl/shr, `48 F7 F1` div rcx, `50`/`59` push rax / pop rcx.

## Next increments

1. Locals and assignments (`int x = ...; x = ...;`), then `if`/`while`.
2. Direct calls, string literals in `.rodata`, globals/BSS.
3. Seed2 written in that subset -> compiles `build/puppy-core-single.c`
   (62 969 B) as the phase gate, then the Core fixed point.
