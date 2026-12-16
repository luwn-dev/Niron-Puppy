# F1-C — cardinality-packed mnemonic headers

3636-byte x86-64 Linux ELF; 23 bytes smaller than F1, 100 bytes larger
than Unified. With Minimal, 3886 bytes. Identical five-mode contract and
fixed frame (139312 bytes plus nested scratch). Internal relocation
records remain the original 16-bit F1 representation.

NiCE compresses two bounded table lengths into a single byte
(key length in low nibble, expansion length in high nibble).
There are 43 mnemonic rows; the table saves one byte per row before
decoder overhead. The short-token specialization separately bypasses
table search when a two-character token cannot match any mnemonic
or named prefix. Validates both HEX nibbles as before. No relaxed syntax.

Canonical HEX, NAS0 and independent .S audit. Research comparison:
https://github.com/LuwnFM/Niron-Genesis/actions/runs/46375351233
(all three jobs successful). See ../../docs/NICE.md for medians and
why the 13-bit plane and prefix profiles remain experimental.
