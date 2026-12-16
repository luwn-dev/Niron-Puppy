# NiCE-Fusion U1 — typed streaming machine records

Experimental compiler-facing binary interface, independent of U0 textual modes. Native hosts Linux x86-64/AArch64 and Windows x86-64; target encodings x86-64 and AArch64. No text scanning, intermediate text buffers, symbol table or heap. The input is a byte stream, and output is raw machine bytes, not an object file or executable.

Header (24 bytes, little-endian): ASCII `NIRONU1\0`, u64 output budget, u64 target (1 x64, 2 AArch64). Then zero or more 16-byte records: opcode, destination, source, raw count (each u8), reserved u32=0, payload u64. EOF must be on a record boundary.

| Opcode | Operation | Fields |
|---:|---|---|
| 0 | Raw bytes | dst/src=0, count 1–8, unused high payload bytes zero |
| 1–2 | RET / NOP | all other fields zero |
| 3–9 | MOV, ADD, SUB, XOR, AND, OR, CMP | dst/src registers; count/payload zero |
| 10 | MOV immediate u64 | dst register; src/count zero |

Two-operand register semantics: dst = dst op src, CMP compares dst and src, MOV copies src. Registers x64 0–15, ARM64 0–30 (no SP or zero register operand). ARM64 immediate always uses MOVZ and three MOVK (16 bytes), x64 movabs 10 bytes. Raw bytes are an explicitly trusted machine-code escape, not a safety guarantee. A compiler must validate its own semantics; U1 validates encoding fields only.

Output budget is checked before each record is emitted; input length and output size are not limited to 64 KiB. No labels or fixups in this interface: use P/L module tools. Status 0 success, 1 I/O, 2 invalid/truncated, 3 budget exhausted. Output before any error is provisional; discard it. Linux default SIGPIPE may terminate instead of returning 1. No command-line arguments required. Kernel frame 64 bytes, plus bounded call/host ABI scratch; OS memory excluded. Windows fixed-base PE without CRT, ASLR or unwind tables. GNU assembler and Python are developer audit tools, not runtime dependencies.

The existing U0 remains unchanged for NAS0–3 and a mode. U1 is not a full replacement for textual NAS or a complete ISA. Additional instruction forms and compiler integration remain pending.

## Canonical native images

| Host | Bytes | SHA-256 |
|---|---:|---|
| Linux x86-64 | 861 | `6568c2157b85586e7d222136f020c24d35175432e57683e14ab133a57430acd6` |
| Windows x86-64 | 5120 | `790d51b58da965e655afd636970c29a9a2c76064b0e58661baace38bf13965db` |
| Linux AArch64 | 892 | `254b615d07e38a71b16da1ccb0bbf454a78e693b2b3f96f54e9577964f5a16af` |

Each host is checked by native execution against the same independent byte oracle: all valid register pairs, immediate boundaries, raw records, malformed fields, truncated streams, exact budgets, and 1 MiB output. Canonical HEX can be materialized by G0. Windows CI uses Windows Server 2022, not a separately tested Windows 10 installation. The PE audit source is generated from the shared kernel and host adapter; canonical symbolic NAS0 for U1 is not yet provided.


[Experimental 2048 B compact Windows PE](experimental/README.md) preserves the loaded code and data at identical RVAs. Canonical and release image unchanged pending native checks.
