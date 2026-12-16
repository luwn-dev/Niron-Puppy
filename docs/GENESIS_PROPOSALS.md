# Genesis G0 and NAS: improvement assessment

Status: analysis only. `vendor/genesis/` is a pinned snapshot (Genesis
`92e2b2c3`); nothing in it is modified. Per AGENTS.md, missing instructions are
proposed as Puppy-owned extensions, not by editing the imported sources.

## G0 — the 250-byte x86-64 seed

Observed from `vendor/genesis/genesis/seed/x86_64-linux.S/.hex`:

- ELF64, one RX `PT_LOAD`, `p_filesz` = 0xfa (250 bytes), entry `0x400078`,
  code starts right after the 120-byte ELF+program header.
- Streaming grammar: two hex digits per byte, whitespace 09–0D and 20,
  `#` comment until LF, case-insensitive hex, exit 0/1/2.
- State lives in registers; the 1-byte buffer is the stack slot from
  `push rax`; persistent stack reservation is 8 bytes.
- **Every input byte costs one `read(0, …, 1)` and every output byte one
  `write(1, …, 1)` syscall.** That is the main cost: a 500 KiB `.nas0` file is
  roughly a million syscalls.

What already exists for speed: `genesis/fast` (buffered), `genesis/simd`
(SSE2), and the documented 222-byte `seed/experimental/hex-lf` profile
(narrower grammar). The minimal seed should stay minimal.

### Proposals (ranked)

1. **Keep the 250-byte image canonical and frozen.** Any change creates a new
   profile, never an in-place edit.
2. **New "G0-buffered" profile (~300–340 B):** read 4 KiB chunks with one
   syscall into the stack frame, decode from the buffer, batch output in a
   second 4 KiB buffer and flush on newline/full. Expected effect: 20–100×
   fewer syscalls at the cost of +50–90 bytes; exit codes, grammar and error
   precedence unchanged. Needs new `.S`/`.hex`, a SHA-256 pair and the same
   differential tests as Fast/SIMD.
3. **Micro-size:** only by narrowing the grammar (already done by the 222-byte
   candidate) or by overlapping code with `e_ident` padding bytes 10–15 (≤ 6
   bytes, high audit cost) — not recommended.
4. **Documentation/tests only, zero bytes:** state explicitly that a CR-only
   file keeps the comment state until LF (same as CRLF files); add a test for
   a dangling nibble (must exit 2) and for SIGPIPE behaviour.

## NAS — Unified (3536 B) and the standalone stages (4701 B)

Known numbers from `vendor/genesis/unified/README.md` and
`docs/UNIFIED_MODEL.md`: unified 3536 B vs 4701 B for the four standalone
stages (3786 B with G0); seven-run median at 128/512 instruction groups:
standalone 1.7219/3.1147 ms, unified 0.7407/1.9471 ms (process start and pipe
I/O included). Both retain the 64 KiB intermediate caps and 256 labels of up
to 31 bytes.

### Real walls for Puppy

1. **64 KiB intermediate cap ≈ ~21 KiB of machine code** (each byte expands to
   two hex digits plus separators). A compiler written on NAS will exceed
   that: our concatenated Core TU is ~70 KiB of C, so a Seed image will be
   tens of KiB of text. Mitigations that exist today: `fusion/typed` (U1,
   streaming typed records, no 64 KiB cap) and the P0–P2 / L0–L1 module
   path. Proposal: document U1 as the > 64 KiB path in `chain.md`, and only
   then consider a `b` mode in Unified that streams with a deferred per-stage
   error state while keeping grammar and first-failure precedence.
2. **256 names × 31 chars** is the next wall (a C compiler needs thousands of
   labels). Do not grow NAS: use U1 or the P symbol tables.
3. **Instruction coverage.** Everything can be raw bytes, but mnemonic support
   shortens a hand-written Seed. Highest-value additions, in order:
   `lea`, `push/pop r64`, `movzx/movsx r64, r/m8|16`, shifts by `cl`,
   `setcc`, `imul r,r`, `div/idiv`, `inc/dec`, 8/16/32-bit `ld/st`,
   `rep movsb`, indirect `call/jmp`. Proposal: a **Puppy-owned prelude**
   (expands these mnemonics into NAS3-accepted lines, or a tiny NAS4 stage
   kept inside Puppy) — vendor/genesis stays untouched and the audit surface
   stays in Puppy.
4. **Direct emission already exists** (`fusion/direct`, U0) and avoids
   generating HEX at both boundaries; adopt U0/ U1 for the Seed build before
   inventing new stages.
5. **ELF headers:** each standalone stage carries 120 B of headers; unified
   already has one. No meaningful gain here.
6. **Byte-class scanner** (256-byte table instead of the chained
   `sub/cmp` ranges) would shave a few percent of decode time at +256 B —
   belongs in Fast/SIMD, not in the minimal profile.

## Recommended sequence for Puppy

1. Measure the current chain on our own input first: `strace -c` on
   `nas a < big.nas3` and a wall-clock run; no change without numbers.
2. Write the Seed so that its NAS3 text stays inside the existing 64 KiB
   limits; if it does not fit, build it with U1 instead of extending NAS.
3. Only then evaluate G0-buffered and a Puppy NAS4 prelude, each as a new
   profile with its own canonical images, SHA-256 pairs and differential
   tests.
