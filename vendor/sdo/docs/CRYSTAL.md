# Crystal native backend

| Target | Current format | Execution evidence |
|---|---|---|
| Linux x86-64 | ELF64 flat/static/stream, B0/E0 | Native CI |
| Linux AArch64 | ELF64 flat/static/stream, B0/E0 | Native ARM64 CI |
| Windows x86-64 | PE32+ flat/static | Windows Server 2022 CI; Windows 10 not separately tested |
| Windows ARM64 | Planned | Not implemented |

Native host Linux x86-64. [D1](../crystal/direct_reg/README.md) lowers checked closed u64 IR directly, [R0](../crystal/fold/README.md) folds pure constant expressions, [T0–T2](../core/packed/README.md) implement packed-data primitives. These are restricted protocols, not full SDO.

[Binder B0/E0](../crystal/binder/README.md) emits an ABI-compatible caller and D1 leaf, binds the fixed RX base (0x400142 x64, 0x400148 ARM64), and checks L0 manifest, linked RX and RO/RW/BSS before packaging. The offline driver uses native P2/P1/L1/L0 and [streaming ELF](../crystal/stream_elf/README.md). [Flat](../crystal/formats/README.md), [static](../crystal/static/README.md) and [layout](../crystal/layout/README.md) remain available for distinct formats and independent regression.

The trusted machine boundary may use addresses; safe IR must not expose raw pointers. Current image budgets do not establish full application memory budgets. General verified multi-function Core IR, cross-section symbol resolution, PE binder, PIE/ASLR, unwind/debug information and Windows ARM64 are pending. Architecture and proof obligations: [manifest](../ARCHITECTURE.md), [index erasure](INDEX_ERASURE.md), [development rules](../AGENTS.md). Additional targets (ARM32/Thumb, macOS, RISC-V, bare metal) are research directions, not implemented platform claims.

ABI references: [Microsoft PE](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format), [Windows x64](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention), [Windows ARM64](https://learn.microsoft.com/en-us/cpp/build/arm64-windows-abi-conventions), [Arm ABI](https://github.com/ARM-software/abi-aa).

## Planned secure native layout

The current fixed-base canonical images remain unchanged. Production userland is planned to use PIE/ASLR-compatible PE, with explicit target layout in Machine IR, PC-relative address generation where applicable, checked relocations, W^X and independent image verification. Fixed layout is a justified opt-in for seed/embedded/RT. See [security profiles](SECURITY_PROFILES.md#3-crystalbackend-migration-plan) and [future design](FUTURE_DESIGN.md). No claim that these targets have already been implemented.
