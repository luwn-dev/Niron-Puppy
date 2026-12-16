# NiCE-Adaptive A1 — checked decoder

808-byte native Linux x86-64 ELF, SHA-256:
3b5abff20d3998bca8295acaed0b1f2e823f27f5260b91b72dbdb63d860d3d92.

Reads exactly one A0 frame (mode byte, u64 little-endian count, payload)
and emits n pairs (value, dense rank 0..20). No header in output.
All five modes, n<=21845, input <=46430 bytes, exact EOF, zero tail
padding, valid ranks, no surplus bytes. B5 rejects base-21 category
ranks >=21^k for the actual group size k and nonzero unused values.
M8 rejects nonzero tail flags and zero/invalid ranks for set bits.
P checks each record's logical bit extent and zero final padding;
a four-byte initialized guard region permits safe dword lookahead.
Only canonical encoding within the selected mode is checked; the
decoder does not require the mode to be size-optimal.

Explicit stack frame 90144 B, no calls, no heap. Input plus guard
ends before output at offset 46448; max output 43690 B. Output
staged until validation succeeds. Status 0 success, 1 I/O, 2
malformed/noncanonical, 3 capacity. Oversized input rejected before
parsing. No authentication, no stable public wire protocol. A valid
but changed frame can decode to changed data; canonicality is not
integrity protection.

A0 + A1 = 1834 executable bytes (two ELF images), excluding G0.
No F1-C integration or measured end-to-end NAS benefit yet.
Independent .S/HEX/NAS0 audit and test-only Python oracles.
Local: 1214 exact round-trips, 3000 random frame soundness checks,
truncation, invalid fields, padding, I/O and max-size cases.
