# Scaling and current boundaries

[Unified](../unified/README.md) and [U0](../fusion/direct/README.md) retain the 64 KiB intermediate/256-label NAS limits. U0 eliminates generated HEX expansion on the two upper boundaries; [U1](../fusion/typed/README.md) adds a separate streaming typed-record interface without the 64 KiB cap; it does not yet replace the full textual NAS pipeline.

For larger preassembled modules, [P2](../fusion/producer/sort/README.md) constructs a sorted index, [P1](../fusion/producer/indexed/README.md) resolves named relocations, [L1](../fusion/modules/README.md) places modules and [L0](../fusion/link/README.md) applies global fixups. [P0](../fusion/producer/README.md) is a compact independent baseline. Disk and OS resources remain outside fixed explicit scratch counts; arithmetic and address limits are checked. Layout aligns absolute addresses and validates relocation ranges.

[Niron SDO / Crystal](https://github.com/luwn-dev/Niron-SDO) implements restricted D1 emission and native B0/E0 ELF binding. A general typed module compiler, cross-section object linking, expanded ISA, DWARF/CodeView and PE binder remain incomplete. See the [ecosystem roadmap](https://github.com/luwn-dev/.github/blob/main/ROADMAP.md).

## Native hosts

U0 has a [native Windows x64 host](../host/windows/README.md) sharing the x64 instruction kernel. The independent seed supports Linux x64/ARM64 and Windows x64. U1 runs natively on Linux x64/ARM64 and Windows x64. Full textual Linux ARM64 NAS and Windows seekable-file linking adapters remain pending; target ISA encoding is not equivalent to native host support.
