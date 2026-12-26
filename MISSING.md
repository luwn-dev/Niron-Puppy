# Missing, partial, or unverified

- The [native path](docs/NATIVE.md) reaches Puppy Core and a restricted preprocessor. Remaining work includes general C compatibility, hosted runtime, full ELF object linking and the TinyCC/GCC build sequence.
- `vendor/genesis/fusion/typed/x86_64-windows.hex` and `generate_windows.py` exist; a standalone `x86_64-windows.S` is not present in the pinned source. Host Windows has generator/templates/HEX, not a standalone `.S`.
- The historical SDO paths `core/verify_v2` and `core/verify_v3` are absent in the pinned source. Existing `verify`, `verify_split`, `verify_packed` are imported separately without inventing those missing files.
- Previously missing baseline, roadmap and self-hosting audit documents are available in `vendor/sdo/docs/`.
- P0–P2, L0–L1 and native SDO core files were imported directly from Git commits rather than reconstructed from chat text; behavioral verification is separate.
- ARM64 and Windows native Puppy bootstrap, formal C-semantics proof, complete GCC build and cross-host reproducibility remain unverified/unimplemented.
- SDO research-only test scripts and inputs outside the selected native reference snapshot are not included. Research-only documentation links may refer to upstream.

