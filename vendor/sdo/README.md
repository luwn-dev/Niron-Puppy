<div align="center">

# NIRON · SDO

**Spacetime Dataflow Ownership**

Bounded memory, causal ownership and native machine-code generation.

[![CI](https://github.com/luwn-dev/Niron-SDO/actions/workflows/genesis.yml/badge.svg)](https://github.com/luwn-dev/Niron-SDO/actions/workflows/genesis.yml) · [Downloads](https://github.com/luwn-dev/Niron-SDO/releases) · [Русский](README.ru.md)

</div>

Niron SDO is a research language architecture (1D–8D → 0D) and experimental native toolchain. It is not yet a complete source-language compiler.

## Principles

- Finite, statically bounded memory; no heap, GC or raw pointers in safe IR.
- Domain-specific indices, packed bit types and physical-byte ownership.
- Partial causal order, without mandatory global ticks.
- Erasure of verified static types, permissions and proof metadata; observable runtime state remains.
- Verified lowering to native code without a mandatory external compiler.

[Architecture and dimensional model](ARCHITECTURE.md).

## Target: provably bounded concurrency

**Memory is a type. Timeouts are causal. Leaks don't compile.**

Planned: BOLT (bounded concurrency), BITE (memory and causal-step budgets), WOOF (ownership evidence), MEoW (independent executable verification), RUNE (causal replay), PURR (developer/AI assistance), PALC (linear channel protocols), RIFT (live ownership handover), Quill (documentation). These are goals of the verified bounded profile, not current compiler guarantees. Static proof metadata remains erased at runtime; external effects and actual buffers have explicit contracts.

[Roadmap and acceptance gates](docs/DEVELOPMENT_ROADMAP.md) · [Complete working baseline (Russian)](docs/NIRON_DEVELOPMENT_BASELINE.ru.md). Priority: reproducible self-hosting, then a surface typechecker and runnable verified demonstration.

## Current tools

| Component | Available functionality |
|---|---|
| [Core V4](core/verify_split/README.md) | Structured ownership, split/merge and branch joins |
| [Core V5](core/checked_alias/README.md) / [V6](core/causal_layout/README.md) | Checked causal reuse and bounded scratch layout |
| [T0](core/packed/README.md), [T1](core/indexed_read/README.md), [T2](core/indexed_write/README.md) | Packed data, checked indexed reads/writes |
| [R0](crystal/fold/README.md) / [D1](crystal/direct_reg/README.md) | Constant folding and closed u64 IR to x64/AArch64 code |
| [Crystal B0/E0](crystal/binder/README.md) | Native D1 module emission and ELF binding |
| [ELF stream](crystal/stream_elf/README.md), [layout](crystal/layout/README.md), [flat](crystal/formats/README.md), [static](crystal/static/README.md) | Native layout and executable format tools |

Native tools run on Linux x86-64. The D1/Crystal ELF path targets Linux x64 and ARM64, both tested natively. Older flat/static PE writers target Windows x64; B0/E0 does not yet support PE. Windows ARM64 and native non-x64 compiler hosts remain incomplete.

## Quick start: compile a binary IR expression

From a source checkout on Linux x64:

```sh
python3 -c "from pathlib import Path; Path('g0').write_bytes(bytes.fromhex(Path('genesis/seed/x86_64-linux.hex').read_text()))"
chmod +x g0
./g0 < examples/direct42-x64.ir.hex > expression.ir
printf '\000\000\000\001\000\000\000\000' > budget.bin
# RO length 1, RW length 0, BSS length 1, one RO byte
printf '\001\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\001\000\000\000\000\000\000\000\000' > sections.bin
sh crystal/binder/compile.sh ir x ./g0 expression.ir budget.bin sections.bin app
./app
echo $?
```

The example returns 42. The offline driver invokes native D1, E0, Genesis P2/P1/L1/L0, B0 and the streaming ELF writer. It publishes only after all stages succeed; shell and system file utilities remain trusted dependencies. Python is only an optional initial byte writer and independent test oracle.

## Experimental source frontend

The [native source seed S0](frontend/seed/README.md) compiles the closed pure
u64 flow/yield subset in [source42.nir](examples/source42.nir) through D1 and
the offline Crystal linker. On Linux x64, with a materialized G0:

```sh
sh frontend/seed/compile.sh x ./g0 examples/source42.nir app
./app
echo $?
```

This is a first source program, not a self-hosting general compiler.

## Experimental typed source

The separate [typed frontend](frontend/typed/README.md) compiles [local u64 declarations](examples/typed42.nir) to a versioned target-neutral typed stream. An [independent native checker/folder](crystal/typed_ir/README.md) validates and lowers this closed pure subset to D1. Both stages reproduce through G0/NAS0; the offline Crystal driver generates Linux x64 and ARM64 ELF. Runtime mutation, branches, general ownership checking and self-hosting remain future work.

```sh
sh frontend/typed/compile.sh x ./g0 examples/typed42.nir app
./app
```

## Developer reference data

[Experimental grammar reference (PURR v0.1)](tools/purr/README.md): actual closed-source grammar card, suggestion-only anchors and tested examples. Optional offline reference CLI, not a complete language assistant or production dependency.

## Boundaries and reference

The current binary IR covers restricted subsets, not the full SDO ownership/type system. Core certificates are not yet universally bound to every emitted operation. A general source frontend, integrated 1D–8D → 0D, general module/section linking, PE binder and self-hosting are pending. Except for source42.nir, the .nir examples describe intended syntax, not accepted source programs.

[Technical reference](docs/README.md) · [Architecture](ARCHITECTURE.md) · [Toolchain profiles](docs/TOOLCHAIN_PROFILES.md) · [Changelog](CHANGELOG.md) · [Roadmap](https://github.com/luwn-dev/.github/blob/main/ROADMAP.md).

[Genesis](https://github.com/luwn-dev/Niron-Genesis) provides the standalone bootstrap and module tools; [Bootstrap](https://github.com/luwn-dev/Niron-Bootstrap) provides offline reproducibility. The pinned copy in genesis/ avoids a network dependency.

## License

[Apache License 2.0](LICENSE). The pinned Genesis code is distributed under the same license ([copy](genesis/LICENSE)); this license overlay does not change the pinned machine sources.


## Naming and syntax

Niron is the language; SDO is its ownership model; Genesis, Crystal and NiCE are toolchain/encoding names. Other subsystem names are internal roadmap labels, not required vocabulary. Prefer ordinary descriptions in user-facing docs and `yield` for normal flow results. In the proposed full language, `bark` returns early from a flow; `break` exits a loop. The experimental seed supports only its documented closed subset. See the [roadmap glossary](docs/DEVELOPMENT_ROADMAP.md).

### Language profile

The new [native NIR2 subset](frontend/typed_v2/README.md) supports `let`/`var`, `%`, `<<` and `>>` with checked operand domains, retaining NIR1. [Language design](docs/LANGUAGE_PROFILE.md) separates SDO invariants from seed limitations and style. General typed Result and bounded concurrency remain planned.

### Native security and future architecture

The project aims for native, reproducible compilation without a mandatory external backend, with independently checkable proof stages and bounded causal resources. See [future design](docs/FUTURE_DESIGN.md). Production ASLR-compatible output and defense in depth are [planned security policy](docs/SECURITY_PROFILES.md), not current seed guarantees. The optional NUC bundle is deferred.
