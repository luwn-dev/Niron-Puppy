# Genesis G0 SIMD

628-byte native x86-64 Linux ELF, SHA-256:
e93b5e10d53092f7f86b738cb2b6ad002aaaba4da916c7e921cdd5f351f963b3.
4096-byte fixed in-place buffer; no heap or calls. Uses baseline SSE2
to validate 16 dense HEX characters and decode eight bytes per vector.
Unsigned lane tests admit only ASCII 0–9/A–F/a–f. Vector path requires
no pending nibble or comment, and a complete 16-byte input block.
On invalid vector candidate defer SIMD for the next 16 positions
and use the strict scalar parser; whitespace, comments and invalid
characters have exactly the Fast grammar. No speculative output.
Fast remains preferable for many formatted inputs. Same buffered
I/O contract as Fast; not identical timing to Minimal. Linux x64 only.
Canonical NAS0 and independent GNU assembler audit in CI.
