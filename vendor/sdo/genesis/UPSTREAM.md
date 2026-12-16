# Standalone upstream

Canonical standalone repository: https://github.com/luwn-dev/Niron-Genesis

Imported revision: `b16a07161edcf3b042fb8853b446dd00b9d72992`.

The machine sources and canonical native images in genesis/ match this
revision byte for byte (24 tracked non-Markdown files at import).
Component documentation can differ to preserve relative links in each
repository. Historical seeds live in the standalone project only.

Niron-SDO intentionally retains a vendored snapshot instead of requiring
a Git submodule or network access during compilation. This is a pinned
vendor import, not a configured Git subtree. Future changes should be
developed in standalone Genesis, imported at an explicit reviewed commit,
and followed by the full Niron-SDO regression suite. Do not silently
follow upstream main or make the bootstrap depend on network availability.

Standalone compact NAS profiles (805/1335/1382/1179 B, 4951 B minimum chain)
passed upstream differential and independent assembler CI at revision
`6199bf0bebd6f42b152a2148b2f6c5ae8577bd5f`. They are optional in upstream
`optimized/`; the vendored default NAS images remain unchanged until a
full downstream compact-profile regression is performed. The SIMD test
fixture performance fix is also applied locally.

## Optional Fusion subset

The P0, L1 and L0 directories in `genesis/fusion/` are copied byte-for-byte from reviewed standalone Genesis revision `6d5b0388b6781dcca756fa8042b961cf3f7f172b` (PR #3, CI run 46407787017). This is an additive pinned subset, not an update to the preceding default NAS snapshot. No network or submodule needed. `tests/test_crystal_fusion.py` verifies G0/NAS0 reproduction, independent source audit and actual Crystal execution. P1/P2 are imported separately below.

## Native index construction subset

The `genesis/fusion/producer/indexed/` and `sort/` directories are pinned to standalone Genesis revision `4ad77572d8886bf023119edeefc92a513e475223` (PR #5, CI run 46411929279). P0/L1/L0 and the default NAS snapshot are unchanged. The native Binder regression audits canonical HEX/NAS0 and independent assembly for both index stages, with offline composition in `crystal/binder/compile.sh`.

The Apache-2.0 license at `genesis/LICENSE` is a distribution overlay for the pinned Genesis source revisions; it does not change the recorded machine-image provenance.
