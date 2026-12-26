# Missing, partial, or unverified

- [Hosted GCC 4.0.4](docs/GCC.md) is verified for C only on Debian amd64. Early glibc, development files and build utilities remain trusted inputs. Upstream regression suites and the transition to a current C++ toolchain remain open.
- The [mixed ABI probe](tests/mixed-abi.sh) fails across TinyCC and GCC for a record containing a long and a double followed by integer varargs. Use the same compiler at both ends of this interface.
- The initial TinyCC translator and ELF writer support the pinned source profile only. General C, GAS and relocatable ELF object linking remain open for the Puppy tools.
- `vendor/genesis/fusion/typed/x86_64-windows.hex` and `generate_windows.py` exist; a standalone `x86_64-windows.S` is not present in the pinned source. Host Windows has generator/templates/HEX, not a standalone `.S`.
- The historical SDO paths `core/verify_v2` and `core/verify_v3` are absent in the pinned source. Existing `verify`, `verify_split`, `verify_packed` are imported separately without inventing those missing files.
- Previously missing baseline, roadmap and self-hosting audit documents are available in `vendor/sdo/docs/`.
- P0–P2, L0–L1 and native SDO core files were imported directly from Git commits rather than reconstructed from chat text; behavioral verification is separate.
- ARM64 and Windows native Puppy bootstrap, formal C-semantics proof, modern GCC build and cross-host reproducibility remain unverified/unimplemented.
- SDO research-only test scripts and inputs outside the selected native reference snapshot are not included. Research-only documentation links may refer to upstream.

