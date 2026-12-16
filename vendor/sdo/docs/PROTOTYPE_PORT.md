# Semantic migration decisions

The early experimental implementation is useful as an algorithmic reference,
not as a build dependency or the source of the current language contract.
The current architecture and AGENTS.md take precedence.

| Earlier mechanism | Decision |
|---|---|
| Linear resource consumption, sibling split/merge | V4 implements the restricted ownership rule in native NAS; additionally prove physical-byte disjointness |
| Checking both branch exits | V4 implements structured ownership-state joins; field initialization, transition validity and interval refinement remain |
| Parser and typed expressions | Adapt grammar selectively once common typed IR exists; do not copy syntax tied to global ticks |
| Lifetime-aware arena reuse | V5 checks release-to-acquire causal edges for overlapping initialized views and lowers those records; V6 adds automatic scratch placement and write-before-read validation; general field initialization remains pending |
| Bounded window/carry | Preserve bounded-memory streaming principle; redesign scheduling and backpressure without ticks |
| AD, XOR rollback, bounded synthesis | Implement after stable typed IR/effect laws; retain only bounded, verified algorithms |
| Vector clocks and serialization | Revisit with actual bounded 7D transport/CRDT semantics; no mandatory global clock or epoch-tagged handles |
| Existing C99 and Rust implementation | Not imported; no production dependency on either |
| Raw pointers and epoch descriptors in safe data | Reject; keep trusted ABI separate |
| Mandatory ticks, global phases and tick-based reuse | Reject; partial causal order and completion proofs instead |

Do not treat reference tests or generated code as a proof of the new
implementation. Every migrated rule must have independent positive and
negative regressions. V4 is a new bounded native verifier, not a full
frontend or a proof of arbitrary machine code. The next steps remain
unified typed IR, integration of V3/V4 with causal ownership and lowering,
field typestate/interval proofs, bounded loops/streams, then 5D–8D.
