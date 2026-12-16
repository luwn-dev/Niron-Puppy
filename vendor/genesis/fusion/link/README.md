# NiCE-Fusion Link L0

Native Linux x86-64 executable, 937 B (SHA-256
8522912b2ed388933a28142993f3df4fc4fa818f458f372dca03a8764201a0fa).
Fixed 4224-byte explicit frame + at most 16 bytes call scratch.
No heap or external runtime. First scaling component, not a complete
object linker or full NAS pass fusion.

Input must be an immutable, seekable file on stdin (not a pipe); keep
input/output distinct. Five little-endian u64 header fields: maximum
output bytes, base address, flat code length, symbol count, relocation
count. Then symbol offsets (u64, 0..code length), sorted non-overlapping
relocations (three u64: patch offset, symbol index, type), raw flat code.
Exact file length. Symbols may denote end boundaries; no unresolved
imports, names, addends, sections or object-file parsing yet. Type 0
ABS64 (base + symbol offset), 1 REL32, 2 REL8 (target minus end of
field), 3 ARM B, 4 ARM BL, 5..18 ARM B.cond EQ..LE. ARM base and
endpoints aligned; branch ranges checked. All patch widths validated.
Placeholders are overwritten; caller is responsible for instruction
and target ABI correctness.

First validate all symbol offsets and relocations without output;
second pass copies gaps in 4096-byte chunks and emits patches.
File offset arithmetic checked against signed Linux file-offset range.
No fixed 64 KiB or 256-symbol cap; budget and actual disk/OS limits
remain. Input must remain unchanged across passes: no protection
against concurrent file mutation. I/O failure may leave partial output;
discard on nonzero exit. Status 0/1/2/3 = success/I/O/invalid/limit.
No authentication, no executable format or debug information emitted.

Materialize with G0; reproduce with Unified NAS0; independent .S audit.
Locally tested 1 MiB, 10001 symbols, 10000 fixups and 563 differential
and boundary scenarios. The tool works with prelaid records, not NAS
source text. [L1](../modules/README.md) generates these records from
indexed flat modules.
