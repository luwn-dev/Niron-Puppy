# Spacetime Equivalence Classes (SEC)

Status: proposed cross-dimensional invariant with executable independent reference
model in research/sec_reference.py. Not yet integrated into the native Niron compiler.

## Semantics

A logical result is distinct from its physical storage and observable effects.
A class certificate authorizes sharing an immutable mathematical value, not
duplicating an exclusive ownership token or suppressing logical events.

Given a finite causal execution fragment, a value descriptor contains:
type and numerical semantics, expression, versioned immutable inputs, causal
prerequisites, effect/ownership summary, gradient contract, storage metric,
availability event and final-use events.

For a proposed representative r of consumers i, prove:

1. Under the established path predicates, result_r = result_i (including
   required floating-point behavior, traps, termination and definedness).
2. The representative is available before each use. Its prerequisite events
   are satisfied. Each original logical gate and external effect is preserved.
   Do not introduce causal cycles, new speculative effects or deadlocks.
3. Exclusive mutable regions are never merged by value equality. Immutable
   shared materialization is allowed only with valid read permissions and
   no observable change of identity. Distinct destination writes still occur
   unless a separate store proof permits eliminating or coalescing them.
4. Any observable derivative, adjoint, rollback state and error semantics are
   preserved. Equality at one sample is not functional or gradient equality.
5. The union of the class's live ranges fits the physical memory plan and
   deadline constraints; choose sharing only if the chosen objective improves.

All of these are obligations, not assumptions. When unknown, keep separate.

## Markers

- R0: proven constant; eligible computation may be folded to an immediate.
- R1: unconditional equivalence under the verified input domain.
- R2: equivalence under a proven guard. Runtime tests guard before sharing;
  false guard executes the original alternatives.
- R3: hypothesis from profiling, AI or static search; no authority to change
  observable execution. Upgrade only through proof. Any future speculative
  use needs bounded rollback, effect isolation and verification before commit.

A speculative prediction is not a proof. Equality classes do not imply
simultaneity; causal readiness and a cost model control scheduling.

## Example

A produces 01,10,01; B produces 10,10. Five logical results, two unique
immutable bit patterns. Constants require no arithmetic, but independent
writes/transmissions still cost resources. If three consumers of 10 share
one immutable buffer, there may be one physical materialization, with three
logical readiness/delivery events. Sequential lifetimes may make recomputation
better than retaining a shared buffer.

For unsigned modular u32: 2*x, x+x, x<<1 are equivalent. For checked arithmetic
the overflow/trap semantics must also be compared. For x*x and 2*x, the guard
x=0 or x=2 is sufficient; it does not prove equivalence for all x.

## Cross-dimensional implementation

1D typed value and arithmetic semantics; 2D metric and storage; 3D region
identity; 4D causal ownership and event gates; 5D derivative/rollback and
hypotheses; 6D equivalence certificates; 7D bounded remote delivery; 8D joint
choice of representative, schedule and storage; 0D erase redundant work.

Cost model J includes computation, guards, materialization, retention, copying,
broadcast, communication, synchronization and memory. Sharing may increase
peak memory. Native production planner must account for size, alignment,
interference, stack, runtime, queues and platform deadlines, not simply count
logical values. General equivalence is undecidable; use a sound incomplete
proof system, with bounded search and explicit refusal of unknown results.

## Reference implementation limits

The independent Python oracle is NOT an implementation dependency or the
final statically allocated compiler. It uses 1–64-bit modular unsigned
expressions, affine canonicalization, constant folding and structural keys.
Finite conditional enumeration is capped at 4096 assignments by default.
It rejects effectful, exclusive and gradient-bearing candidates for sharing.
It tracks immutable input epochs and exact causal gate equality; a fixed
linear extension of the event order is supplied, so no rescheduling is
attempted. It greedily picks available representatives, tests inclusive
live intervals and reports peak result bytes and modeled arithmetic work.
These counts exclude platform costs and are not performance measurements.
A Python reference interpreter is permitted to use host containers; the
native port must use bounded topos and checked capacity. R3 never rewrites.
General floating-point equality, e-graphs, SMT proofs, real native
lowering, distributed/gradient-aware certificates and scheduling remain future
work. The strict 4D/6D checker must validate compiler-provided effect and
causal metadata, not trust arbitrary user labels.

## Prior art to study

Global value numbering (GVN), common subexpression elimination (CSE), equality
saturation and e-graphs (Tate et al.; Willsey et al.), value prediction
(Lipasti et al.), instruction reuse (Sodani and Sohi), silent stores and
hardware resource sharing. SEC is a proposed composition under SDO invariants,
not a claim that its constituent mechanisms are new.

## Нативный R0

[Crystal Fold](../crystal/fold/README.md) реализует R0 для закрытого чистого u64 IR D0/D1: compile-time evaluation, no runtime expression metadata, обязательная валидация входа. Python reference остаётся независимой моделью более широких R1/R2/R3 и тестовым оракулом, не зависимостью нативного backend.
