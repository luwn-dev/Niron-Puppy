# Genesis G1a — numeric-label assembler

Native 827-byte Linux x86-64 ELF, no libc, heap or external assembler at runtime.
A deliberately small stage between G0 and G1. The input is a flat byte image with
symbolic numeric labels and relocation directives, NOT a mnemonic assembler.

Grammar: case-insensitive hexadecimal HH emits one byte; ASCII whitespace
separates tokens; # comments end at LF/EOF. Adjacent pairs/directives are allowed.
The two hex digits of a token must be contiguous.

| Token | Meaning |
|---|---|
| HH | literal byte |
| @HH | define numeric label 00..FF at current output offset |
| !HH | signed rel8 from end of field to label |
| %HH | signed little-endian rel32 from end of field to label |
| ^HH | AArch64 B imm26 (target - instruction address, divided by 4) |
| ~HH | AArch64 BL imm26 (same displacement) |
| GHH..THH | AArch64 B.cond imm19, uppercase markers G..T encode condition 0..13 |
| &HH | unsigned little-endian 32-bit file offset of label |

Pass 1 assigns labels; pass 2 emits and resolves forward/backward references.
Input and output each limited to 65536 bytes, 256 labels. Duplicate/undefined
labels, truncated tokens, invalid characters, rel8 overflow and non-four-byte-aligned ARM64 branch offsets/targets fail with code 2. ARM64 imm26 and imm19 fit by the 64 KiB output limit.
Capacity overflow returns 3; I/O error returns 1 (SIGPIPE can terminate on Linux).
Syntax errors produce no output; I/O errors may leave partial output.
Explicit stack reservation: 132112 bytes plus at most 16 bytes of return addresses;
OS initial stack and kernel are outside this bound. No recursive calls or dynamic
allocations. The program does not enforce its own executable target format:
it produces flat bytes; the source supplies headers and opcodes.

## Reproduce from G0

Starting with a materialized executable G0 seed:

```sh
./seed < genesis/assembler/x86_64-linux.hex > nas0
chmod +x nas0
./nas0 < genesis/assembler/x86_64-linux.nas0 > nas1
chmod +x nas1
./nas1 < genesis/assembler/x86_64-linux.nas0 > nas2
cmp nas0 nas1 && cmp nas1 nas2
```

The symbolic self-source contains 72 branch/call relocations. The .S file is
a readable external audit representation, not a required bootstrap dependency.
ELF metadata currently uses literal constants. G1a emits x86-64 and ARM64 B/BL branch
relocations and generic bytes, so it is not yet a full AArch64 instruction
encoder, PE/ELF linker or Windows-native host assembler.

ARM64 B/BL and B.cond implemented; section relocations and native Windows/ARM64 host builds remain pending.
