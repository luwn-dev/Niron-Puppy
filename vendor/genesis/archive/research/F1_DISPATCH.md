# F1-16 dispatch and record layout audit

Baseline F1-C: 3636-byte ELF, internal records (payload, ASCII marker
or zero). The numeric kernel already shares ARM conditional branch
handlers, and has no pointer jump table. NAS1 writes binary records
in full composition mode. Separate textual interfaces must remain exact.

## Evaluation of proposals

* Byte offsets into pointer tables: x86-64 addressing already supports
  base + index*8 in one instruction, so replacing an index with a scaled
  byte offset does not automatically remove an instruction. Offsets
  into code handlers are a different technique: all legal targets
  must be proven, range checked at construction, and within the
  chosen offset width. The 14 ARM conditional cases share a handler
  that still needs the condition field. There is no 21-entry pointer
  table in F1-C to remove (no hypothetical 168 B saving).
* Sign flag: all current ASCII markers are below 128. Adding bit 15
  requires setting it in the producer and clearing it in the consumer;
  the zero/nonzero category already distinguishes raw bytes. The
  alternative is tested, not assumed faster.
* Direct binary emission: already present in F1/F1-C. NAS2 and NAS3
  retain intermediate text; removing these is a separate fusion
  project. Do not remove separate modes' observable textual output.
* LODSW/STOSW: 66 AD/66 AB are two bytes, require RSI/RDI and known
  DF, and are not universally faster. Register moves, input bounds,
  output limits, pass selection and loop control count too. AX
  partial-register semantics and AH/REX restrictions must be respected.

## Native experiments

[Archived sources](README.md)
commit 4c62f6d8c6bcc37a2d4a6693d0132390c40448c8.
[Successful CI](https://github.com/LuwnFM/Niron-Genesis/actions/runs/46379474080).

The direct profile loads AX once, advances RBX, and saves the payload
in CL across marker dispatch, eliminating a second read and the raw
pair call. All marker paths preserve CL until the binary pair handler.
The string profile moves the numeric cursor to RSI and uses LODSW.
The sign profile uses the string profile plus marker bit 7 set in
the producer, cleared in the consumer. Public modes unchanged.
All candidates use the same frame and intermediate limits.

| ELF | Bytes |
|---|---:|
| F1-C | 3636 |
| direct | 3640 |
| string | 3635 |
| sign | 3642 |

31 shuffled repetitions per workload, median wall-clock ms including
process launch and pipe I/O, identical outputs and status checked:

| Workload | F1-C | Direct | String | Sign |
|---|---:|---:|---:|---:|
| 21845 raw bytes | 0.63693 | 0.63330 | 0.64085 | 0.63547 |
| 16384 RET | 0.69587 | 0.69041 | 0.69227 | 0.69320 |
| 512 mixed groups | 0.40381 | 0.40374 | 0.40611 | 0.40053 |
| 8192 named jumps | 0.60275 | 0.60711 | 0.61023 | 0.61429 |
| 1500 ARM relocations | 0.52082 | 0.49833 | 0.50681 | 0.50963 |

1080 scenarios compared in all five modes, I/O failure checks,
independent GNU/Clang register/immediate/memory encoding oracles.
No consistent speed improvement established; one-byte string-profile
reduction does not justify replacing the tested baseline yet. Keep
the three candidates in the archive; no canonical production
image or SDO import for them. Continue deeper pass fusion and actual
relocation trace profiling instead of relying on instruction counts.
