# History

- Initial strict Minimal: 331-byte Linux x64 ELF.
- Compact Minimal: 255 bytes, strict grammar retained.
- Buffered Fast: 344-byte ELF, 4096-byte in-place buffer.
- Current Minimal: 250 bytes; Fast: 319 bytes; SSE2 SIMD: 628 bytes.
- NAS0–NAS3: independent native bootstrap stages for x64 and AArch64 instruction subsets.
- Standalone Genesis extraction from Niron SDO, with native CI, independent oracles,
  benchmark harness and historical seeds.

Historical versions are not part of the current minimum toolchain.

- Compact NAS profiles: 805/1335/1382/1179 bytes, 4951-byte minimum chain; full differential and native reproduction tests. Fixed quadratic SIMD fixture construction and added CI timeouts. Published measured rel32 and full pipeline comparisons.

- NAS Unified: 3536-byte ELF, standalone-compatible modes and full composition. Shared bounded workspace, native canonical image and differential regression; intermediate text retained.

- F1 binary record fusion: 3659 B, virtual intermediate caps, buffer role exchange, packed mnemonic expansions. NCB research model and finite representation checks.

- NiCE research: compare 13-bit split planes, prefix encoding and packed table headers. Publish optional F1-C (3636 B), retain 16-bit internal records; document measured selection.

- NiCE-Adaptive A0: checked native selection and encoding across five representations, 1026-byte ELF, exact framed sizes and deterministic cost policy, canonical NAS0/HEX. No default-chain change.

- NiCE-Adaptive A1: checked native decoder for all five A0 representations, 808-byte ELF, exact lengths/ranks/tails, staged output and native reproduction.

- NiCE-Adaptive A2: fixed-block size selection with global fallback and checked decoder, preserving A0/A1; canonical images and regression.

- NAS F2-Sparse: optional 3842-byte profile, separate raw/event streams, raw-only fast path, second pass over events, real canonical-image benchmark. F1-C unchanged.

- NiCE-Fusion Link L0: 937 B streaming prelaid relocation layer, tested beyond legacy 64 KiB/256-symbol caps. Archive historical seeds, standalone compact baselines and F1; rename NiCE documentation/code paths and retain regression tests.

- NiCE-Fusion U0: 3913-byte optional profile, one-byte group tags, shared remaining virtual budget, binary groups across NAS3/NAS2/NAS1 and sparse relocation pass.

- NiCE-Fusion L1: native indexed module placement, checked alignment and module-local patch bounds, emitting an L0 manifest without a hosted runtime.

- NiCE-Fusion P0: experimental 952 B native named-module producer, checked table extents, unique names, indexed L1 output, canonical NAS0/HEX and independent regression. Quadratic baseline; Crystal IR emitter and scalable index pending.

- NiCE-Fusion P1: optional 1050 B indexed producer, checked sorted symbol-ID permutation and binary search, exact P0/L1 output, 10k symbols/relocations. Index construction and Crystal emitter pending.

- NiCE-Fusion P2: 1295 B native in-place disk heapsort, checked NIRONP1 → NIRONP2 construction, constant explicit memory, 10k symbols/relocations, same-output P0/P2+P1 comparison and independent audit. Crystal emitter/binder pending.

- Native Windows x64 U0 host: shared NAS kernel, PE32+ WinAPI adapter, canonical 9216 B image, 1045 native differential scenarios, binary handle and broken-output tests. Linux ARM64 NAS and Windows module linking remain pending.

- NiCE-Fusion U1: fixed-record streaming encoder, x64 and AArch64 targets, native Linux x64/ARM64 and Windows x64 hosts, output budget without 64 KiB cap. Restored historical benchmark sources; archived binaries remain excluded from releases.
