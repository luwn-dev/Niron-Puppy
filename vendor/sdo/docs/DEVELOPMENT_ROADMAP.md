# Niron SDO — roadmap beyond the bootstrap

Status: agreed development direction, not implemented product guarantees. The [architecture](../ARCHITECTURE.md) and [implementation rules](../AGENTS.md) remain normative. The complete [working baseline (Russian, including historical proposals and audit notes)](NIRON_DEVELOPMENT_BASELINE.ru.md) is a research log; its latest naming decision supersedes earlier candidate names.

> **Memory is a type. Timeouts are causal. Leaks don't compile.**

This is the objective for the verified bounded profile: rejected programs include unknown/exceeded managed-memory budgets, illegal resource transfers, and tasks escaping their scope. No claim is made about system-wide OOM, arbitrary termination/deadlock freedom, native machine code safety without a sound binding, or physical deadlines without a platform timing model.

The labels below are working internal names; prefer plain descriptions in public docs. No new acronym is required in the language syntax or CLI.

| Working name | Meaning | Acceptance gate |
|---|---|---|
| BOLT | Bounded Ownership and Linear Tasks | Typed scope/spawn and bounded channels, compositional move/close, cancellation and scoped join; real positive/negative tests |
| BITE | Budget Inference for Task Execution | Overflow-safe bounds for managed memory and causal steps, including stack, payloads, scheduler and cleanup; reject unknown bounds |
| WOOF | Witness Of Ownership and Flow | Versioned compositional evidence linked to verified IR and machine layout; preserve V0–V6/T0–T2 |
| MEoW | Machine-checkable Evidence of Ownership and Well-formedness | Independent executable verification with sound code-to-evidence binding; detached or non-loaded evidence, no mandatory runtime proof bytes |
| RUNE | Replay Using Niron Events | Bounded recording of task instances, causal edges, message pairing, decisions/external inputs; versioned replay, detect divergence |
| PURR | Parser-guided Understanding, Repair & References | Versioned grammar card, tested examples, stable diagnostic JSON, conservative safe fixes and best-effort translation |
| PALC | Protocol Assurance for Linear Channels | Dual endpoint protocol automata, state transitions and error/cancellation paths; separate proof of progress |
| RIFT | Resource-preserving In-flight Flow Transfer | Safe-point linear handover, bounded staging memory, ABI/state compatibility, failure and delivery semantics |
| Quill | Documentation generator | Versioned semantic/API documentation, generated from actual supported syntax |

Additional goals: bounded error propagation (CAGE candidate), distributed bounded channels (BOND candidate), platform-specific WCET (METER candidate), canonical formatter and test/build/doc/package tooling. The named core technologies are design targets, not a guarantee of trademark availability.

## Delivery sequence

1. Preserve and compare G0, NAS, U0/U1, P/L, V/T, Crystal and frontend independent contracts and canonical bytes; measure executable sizes, stack/workspace and speed. Keep architecture/host targets explicit. The restricted [native source seed](../frontend/seed/README.md) is integrated in main; its source-to-ELF experiments do not establish self-hosting.
2. Minimal native source frontend, unified typed IR, finite symbol/variable domains and verified control flow; no mandatory hosted compiler, assembler/linker or network after initial seed. Reproducible self-hosted generations; compare bytes under fixed inputs.
3. Static resource budgets and structured concurrency, with linear Result/match: CFG terminal edges vs joins, loop invariants, ownership transfer and physical-byte exclusivity, dynamic causal accounting distinct from V4 static event_count. A verifier extension must be explicitly versioned. No silently consumed resources. Test parse_pool and rejected use-after-move/leak/over-budget fixtures.
4. [PURR v0.1 reference data](../tools/purr/README.md) provides the actual supported seed grammar, advisory anchors and checked examples; full check/fix must use the real parser/typechecker. Treat semantic changes, signedness, mutability, visibility and comments as review-only unless proven safe. No mandatory LLM in the trusted toolchain. Preserve fmt/build/test/verify/replay ergonomic commands.
5. Causal replay and independently checked executable evidence: fix draft layouts, lengths, IDs, validate untrusted encodings, define TCB and artifact binding. Hashes alone are not semantic proofs. Separate compile replay and runtime replay.
6. Linear protocols, resource handover, distributed channels and bounded error propagation; physical WCET only for modelled target/platform. No assertions of network latency, progress, novelty or certifications without evidence.

The baseline contains older proposed code, format sketches, illustrative outputs and contradictions; do not copy them as validated implementation. No requirement to make proof metadata part of runtime or to change existing wire formats prior to reviewed contracts.

## Acceptance

- Native source and generated bytes: independent assembler/HEX/NAS checks, exact oracle, every byte/EOF and bounds, EINTR/short read/write, malformed inputs; both Linux ISAs and Windows targets when supported. Measure size separately from working memory.
- Bounded profile: prove finite live memory including actual payloads, control-flow ownership on reachable paths, safe cancellation, deterministic definition of causal budget; reject unproven cases. Do not equate linearity with termination.
- Publish runnable positive and rejected negative examples with actual diagnostics and recorded evidence. Marketing promises remain targets until verified.
- Keep old Niron-Lang outside this migration.

## Native machine IR and optimization research

Keep G0 canonical/full-grammar and standalone, with separate measured candidates (HEX+LF seed, buffered scalar/SIMD, ordinary ELF/PE). Preserve contract and pin changes behind independent oracle and native target CI. No promised byte minimum or speedup without measurements. Crystal advances through a common typed IR, target-specific legalization/selection and explicit machine IR, mechanically verified emission and layout. Planned commands: `niron mir dump`, `niron mir emit --target=...`, `niron mir roundtrip`. Start with finite operands, registers and labels, mov/add/sub/cmp/branches and later ABI call/ret; preserve current D0/D1 wire contracts via adapters and check exact bytes. No mandatory external backend in self-hosting path. See the [complete baseline](NIRON_DEVELOPMENT_BASELINE.ru.md) for experiments and acceptance gates.

### First implemented typed IR slice

The [new native frontend](../frontend/typed/README.md) and [NIR1 checker/folder](../crystal/typed_ir/README.md) implement single-initialization locals in a closed pure u64 flow. The wire is target-neutral with explicit `u64` type, bind/load ordinals and exact return. Native checker independently rejects malformed inputs and emits the existing D1 protocol. G0/NAS0 reproducibility, independent oracle and native x64 execution pass locally; CI includes ARM64 artifacts. General runtime variable allocation and control flow, causal/linear resource checks, target-specific machine IR and self-hosting remain open. Next: explicit checked mutable storage or nonconstant values, then control-flow edges and path-sensitive joins rather than unbounded constant evaluation.

## Native NIR2 arithmetic milestone

Implemented the separate closed u64 NIR2 source/lowering profile: exact `let`/`var` aliases, checked remainder and shifts, precedence and offline Crystal integration. NIR1 remains unchanged. Next: widen the typed language with explicit arithmetic contracts, verified nonconstant operands and typed Result paths; this is not yet a self-hosting compiler. See [Language profile](LANGUAGE_PROFILE.md).

## Next architecture and security milestones (2026-12-16)

See [future design](FUTURE_DESIGN.md) and [security profiles](SECURITY_PROFILES.md). Priority: complete native bootstrap and Machine IR; independent proof chain; typed contracts, checked arithmetic and capabilities; bounded causal scheduling and structured concurrency; production PIE/ASLR-compatible PE, ABI and explicit FFI boundary; replay and bounded nondeterminism; NiCE semantic compression in its separate track; then optional NUC, reverse debugging and distributed execution. The existing fixed-base byte contracts remain canonical for seed profiles. No proof, self-hosting or security claim may be reported as implemented before its acceptance tests.
