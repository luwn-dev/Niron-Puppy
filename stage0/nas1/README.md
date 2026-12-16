# NAS1 / Genesis G1b — named symbols and mnemonic lowering

Native Linux x86-64 frontend, 1344-byte ELF, no libc, heap, compiler or external assembler required after G0 materialization. NAS1 lowers text to NAS0; G1a resolves numeric labels and writes a flat image.

Syntax: whitespace-separated tokens; # comments through LF/EOF. Identifiers are case-sensitive ASCII [A-Za-z_][A-Za-z0-9_]{0,30}. Hex pairs are case-insensitive. Interning assigns 00..FF in first-appearance order, including forward references. No hash collisions because equality is checked on the actual name bytes.

| Token | Meaning |
|---|---|
| HH | Raw byte |
| :name | Label definition |
| !name | Signed relative 8-bit relocation |
| %name | Signed relative 32-bit relocation |
| a64.b:name, a64.bl:name | ARM64 B/BL symbolic PC-relative branches |
| a64.b.C:name | ARM64 conditional branches, C = eq/ne/hs/lo/mi/pl/vs/vc/hi/ls/ge/lt/gt/le |
| jb/jae/jbe/ja/jl/jge/jle/jg:name | x86-64 signed/unsigned near conditional branches |
| &name | Unsigned 32-bit file offset |
| ret, nop, syscall, ud2, int3 | x86-64 fixed encodings |
| jmp:name, call:name, je:name, jne:name | x86-64 relative 32-bit instruction |
| jmp8:name, je8:name, jne8:name | x86-64 relative 8-bit instruction |
| a64.ret, a64.nop, a64.svc0 | Fixed AArch64 instruction encodings |

Example: :start nop jmp8:end aa :end ret &start

The NAS1 frontend does not yet validate ISA legality or distinguish target sections; raw bytes and cross-ISA mnemonics are intentionally supported. It is not a full instruction assembler: register operands and immediates are handled in NAS2, executable headers by Crystal; general section relocations are pending. Undefined/duplicate labels and rel8 overflow are validated by G1a. Use both stages and stop on any nonzero exit; no output is emitted on NAS1 syntax/capacity errors.

Maximum input 65536 bytes, generated NAS0 text 65536 bytes, 256 names of at most 31 bytes. Explicit stack frame 139280 bytes: input 65537 bytes plus padding, output 65536 bytes, symbol records 8192 bytes. One additional return address (8 bytes) is used by hexcheck. OS initial stack is excluded. No recursive calls. Exit 0 success, 1 I/O error (Linux default SIGPIPE can terminate), 2 syntax, 3 limit. The bounded output is written only after successful tokenization.

## Bootstrap

Given materialized G0 named seed and G1a named nas0:

```sh
./seed < genesis/nas1/x86_64-linux.hex > nas1
chmod +x nas1
./nas1 < genesis/nas1/x86_64-linux.nas1 > self.nas0 &&
./nas0 < self.nas0 > nas1-next &&
chmod +x nas1-next &&
cmp nas1 nas1-next
```

The canonical .nas1 source includes its ELF header, labels, symbolic branches, fixed instructions and raw bytes for instructions not yet supported. It is an auditable intermediate assembly source, not a fully mnemonic implementation. The image was initially generated using GNU as for independent development; the bootstrap subsequently does not require that assembler. The companion .S provides the independently rebuildable audit source. Linux x86-64 is the only native NAS1 host today; AArch64 fixed opcodes are cross-output only.

SHA-256 of machine image: 418520102954cdb601da88ea631a51937ead481293433362df1827dd54d4dfc1.
