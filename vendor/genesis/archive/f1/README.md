# NAS Fusion F1 (archived baseline)

Historical native Linux x86-64 ELF, 3659 bytes (+123 versus Unified,
-1042 versus the four compact stages). Minimal + F1 = 3909 bytes.
Explicit frame 139312 bytes + at most 24 bytes nested scratch. No heap,
libc, dynamic loader or external assembler in the production path.
The canonical HEX and symbolic NAS0 reproduce the image.

Modes 0–3 preserve standalone contracts. Mode a composes NAS3/2/1/0.
NAS3 and NAS2 still use text expansions, but the buffers exchange roles
instead of copying their contents. NAS1 emits internal 16-bit records:
low byte payload (raw byte or numeric label ID), high byte zero for raw
or the existing NAS0 marker. The numeric kernel consumes these directly.
Two passes retain the original duplicate-label and relocation precedence.
The old virtual NAS0 text cap remains: 3 bytes per raw record, 4 per
label marker; count checked before output. The record buffer is internal
and not an external input format. The table stores 44 native expansion
bytes rather than 132 text bytes. Standalone NAS1 regenerates exact
canonical HEX, preserving case of user-provided raw tokens.

All earlier limits and stage failure precedence are retained. External
I/O timing need not match separate processes. Output provisional until
success. No runtime CPUID requirement beyond ordinary x86-64.
The old Unified remains the smallest full-profile ELF (3536 bytes).
F1 is an experiment in reduced intermediate traffic, not a fully fused
single-pass assembler.

CI run [46372441498](https://github.com/LuwnFM/Niron-Genesis/actions/runs/46372441498):
all three jobs green; 1282 differential input scenarios, five modes,
35804 independent instruction encodings. Seven-run medians:

| Mixed groups | Separate | Unified | F1 |
|---|---:|---:|---:|
| 128 | 1.2950 ms | 0.6384 ms | 0.6005 ms |
| 512 | 2.4156 ms | 1.5062 ms | 1.4561 ms |

These are single-environment measurements, not guaranteed improvements.
The added 123 executable bytes may not be worthwhile for all profiles.
See [NCB](../../docs/COMPUTATIONAL_BOUNDS.md) for lower bounds and future work.
