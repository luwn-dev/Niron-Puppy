<div align="center">

# NIRON · GENESIS

**Native bytes. Reproducible origins.**

Minimal bootstrap, assembler, lossless encodings and native binary tooling.

[![Native CI](https://github.com/luwn-dev/Niron-Genesis/actions/workflows/genesis.yml/badge.svg)](https://github.com/luwn-dev/Niron-Genesis/actions/workflows/genesis.yml) · [Downloads](https://github.com/luwn-dev/Niron-Genesis/releases) · [Русский](README.ru.md)

</div>

## What you can use

| Tool | Purpose | Host |
|---|---|---|
| [G0](genesis/seed/README.md) | Strict streaming HEX to bytes; 250 B Linux x64 | Linux x64/ARM64, Windows x64 |
| [Fast](genesis/fast/README.md) / [SIMD](genesis/simd/README.md) | Buffered or SSE2 HEX decoding | Linux x64 |
| [Unified NAS](unified/README.md) | Compact assembler; 3536 B | Linux x64 |
| [F1-C](fused/compact/README.md), [F2-Sparse](fused/sparse/README.md), [U0](fusion/direct/README.md) | Alternative assembler profiles | Linux x64; [U0 Windows x64](host/windows/README.md) |
| [U1](fusion/typed/README.md) | Streaming typed instruction records; no 64 KiB cap | Linux x64/ARM64, Windows x64 |
| [P0](fusion/producer/README.md), [P1](fusion/producer/indexed/README.md), [P2](fusion/producer/sort/README.md) | Named modules, index resolution and construction | Linux x64 |
| [L1](fusion/modules/README.md) / [L0](fusion/link/README.md) | Flat-image layout and relocations | Linux x64 |
| [NiCE-Adaptive](adaptive/README.md) / [A2](adaptive/blocks/README.md) | Checked lossless record encoding/decoding | Linux x64 |

NAS encodes supported x86-64/AArch64 instructions. U0 runs natively on Windows x64 (no WSL or CRT); P0–P2/L0/L1 still require Linux x64. These tools can be used independently for bootstrap, binary generation and flat images; they are not a full language compiler, OS or ELF/COFF object linker. Native executable sizes exclude OS memory and working buffers.

## Quick start

Download a matching binary from Releases when available, or materialize the canonical HEX with an independently trusted byte writer. Linux x64 example:

```sh
python3 -c "from pathlib import Path; Path('g0').write_bytes(bytes.fromhex(Path('genesis/seed/x86_64-linux.hex').read_text()))"
chmod +x g0
./g0 < unified/x86_64-linux.hex > nas
chmod +x nas
./nas 0 < unified/x86_64-linux.nas0 > nas-rebuilt
cmp nas nas-rebuilt
./nas a < examples/memory42-x64.nas3 > machine.bin
```

NAS modes 0–3 expose individual stages; a composes them. All current NAS profiles retain a 64 KiB intermediate limit and 256 numeric labels. Use binary module tooling for larger preassembled payloads. Stage outputs are provisional until success; never overwrite a valid artifact on failure. Component READMEs specify exact input, output, budget and status contracts.

## NiCE and scaling

NiCE (Niron Cardinality Encoding) selects exact representations by cardinality and measured processing costs. Dense16 is used in F1-C, sparse records in F2, and U0 avoids generated HEX at both upper-stage boundaries. Adaptive A0/A1 selects whole-stream formats; A2 can select per 256-record block. [Format comparison and research](docs/NICE.md) · [Adaptive contracts](docs/NICE_ADAPTIVE.md).

P2 constructs a sorted index in the staged output, P1 resolves names, L1 places modules, and L0 applies relocations. P0 is a compact independent resolver. This path has been tested with more than 64 KiB and 10,000 symbols/relocations. Fixed explicit scratch memory does not imply a bound on OS page cache or application memory.

```sh
./nice-sort < named.bin 1<> indexed.bin
./nice-indexed < indexed.bin > modules.bin
./nice-layout < modules.bin > manifest.bin
./nice-link < manifest.bin > image.bin
```

Run in a new private staging directory with an empty read/write index file; publish only if every stage returns success. See the tool contracts for binary formats. Executable formats and typed IR are handled by [Niron SDO / Crystal](https://github.com/luwn-dev/Niron-SDO).

## Verification and documentation

After the initial seed, the native path needs no hosted compiler or heap allocator. Canonical HEX/NAS sources, independent assembly audits and native CI verify the images. [Technical reference](docs/README.md) · [Benchmarks](docs/BENCHMARKS.md) · [Changelog](CHANGELOG.md) · [Roadmap](https://github.com/luwn-dev/.github/blob/main/ROADMAP.md).

Historical comparison fixtures in archive/ are not release tools.

## Relationship to the SDO roadmap

Genesis remains the small auditable bootstrap and native assembly/module path. The [SDO development roadmap](https://github.com/luwn-dev/Niron-SDO/blob/main/docs/DEVELOPMENT_ROADMAP.md) adds future verified resource budgets, ownership evidence and causal replay above it; these guarantees are not properties of arbitrary raw NAS or machine bytes. Preserve each stage, host/target contract, canonical HEX/NAS and differential tests. No new mandatory compiler/runtime dependency.

## License

[Apache License 2.0](LICENSE).

### Seed optimization research

The canonical 250-byte x64 G0 is unchanged. An isolated [222-byte HEX+LF candidate](genesis/seed/README.md#experimental-hexlf-profile-not-canonical) keeps conventional ELF headers and deliberately narrows the grammar. Fast and SSE2 SIMD are already available; local measurements compare identical decode outputs. Future NAS optimization includes bounded token dispatch, safe comment scanning and staged fusion; no promised throughput or minimum size. NAS is not a general-purpose compressor.
