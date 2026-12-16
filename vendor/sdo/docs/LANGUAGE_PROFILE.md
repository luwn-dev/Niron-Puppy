# Niron — semantic constraints and language choices

Status: agreed design direction, except the explicitly implemented closed
NIR2 source subset. This document supersedes older blanket forbidden lists
in the research baseline; it does not change the SDO laws.

## Semantic requirements, not lists of forbidden spellings

1. **No-Heap:** no unbounded/general dynamic allocation or hidden GC in
   the safe profile. All live managed storage has a statically established
   bound. Conventional heap-backed Box/Rc/Arc/Vec/HashMap are not provided
   as such; bounded arena-backed counterparts may be designed. Their names
   are not forbidden tokens and bounded buffers need not have one exact length.
2. **Linear Consumption and typestate:** no unchecked aliasing, arbitrary
   memory addresses or disappearing linear resources. Safe mutable storage,
   read-only/exclusive views and bounded dispatch can satisfy these laws;
   `ref`, `mut`, `dyn` are not inherently unsafe. The current surface
   profile does not implement these spellings and no safe `unsafe` escape exists.
3. **Causal ordering:** no implicit unbounded task creation, hidden queues
   or unchecked overlap of resource lifetimes. Structured asynchronous
   syntax could be added only with a bounded causal lowering; the word
   async/await is not intrinsically incompatible with SDO. Physical clocks
   belong to explicitly modelled platform contracts.
4. **Bounds and erasure:** finite-width representations and explicit
   operation/region invariants, not a single universal integer type.
   The bootstrap profile supports u64 only. u32/i32, finite bits/index
   domains, fixed-point and floating point are compatible in principle
   with the manifest, subject to representation, rounding, overflow,
   NaN and backend contracts. No implicit signedness or width conversions.
5. **Explicit resource completion:** arbitrary aborts/exceptions cannot
   silently drop linear obligations. Every reachable error/return path
   must be verified. System crashes and external termination are outside
   the full language guarantee.

## Accepted design decisions

- `let` and `var` are exact declaration aliases in NIR2; neither implies
  Rust ownership/constness or hidden copying. Both currently bind once;
  reassignment, if introduced, must have explicit checked semantics.
  Use `var` in existing canonical examples; `let` is equally valid.
- `%`, `<<`, `>>` are permitted operators. For unsigned u64, remainder
  requires divisor >0; shift count must be in 0..63. Left shift truncates
  modulo 2^64; right shift is logical. No CPU-dependent count masking.
  Precedence: remainder above add/sub, shifts below add/sub; all left-associative.
  NIR2 checks these conditions on closed values at compile time. For future
  nonconstant values the strict operation needs a proof of preconditions,
  otherwise use an explicit checked operation returning a typed result.
  Do not silently substitute zero or trap. Multiplication and other operators
  can be added under their contracts; being unsupported by a seed is not a ban.
- `bark err(e)` is an explicit typed early return from a Result flow, not
  a panic or an unwind. It must obey the return type and resource completion
  obligations on every reachable edge. `panic!` is not shipped as an alias:
  its conventional abrupt-termination meaning would be misleading.
  A future `unwrap` may be a proven-success extraction; an unproven
  extraction must use match, `?` or explicit error return rather than
  an implicit abort. These features remain language design, not NIR2 support.

## Syntax/style choices (not laws)

- `flow`, `enum`, qualified names with `.` and a small set of
  declaration forms are language syntax, not mandatory consequences of SDO.
  Records, interfaces, generics and safe borrows may be specified later.
- Current seed uses // comments. Block comments and macros are absent
  for parser/toolchain simplicity, not because they necessarily violate SDO.
  IO is planned as explicit functions, not mandatory macros.
- Preferred string spelling is `str`, with explicit storage/length
  contracts; no hidden heap, unchecked slices or silent ownership changes.
  Bounded string-value and view representations can both satisfy SDO.
- PURR distinguishes unsupported syntax in a specific profile from an
  actual semantic violation. Never suggest replacing signed integers
  with unsigned integers or a panic with typed error as a safe automatic fix.

## Implementation boundary

NIR2 is the first native profile admitting the four new spellings, while
NIR1 and all other canonical bootstrap seeds retain their old contracts.
No general runtime typechecking, control flow, mutable storage, strings,
async, user-pointer or Result syntax is claimed implemented here.
