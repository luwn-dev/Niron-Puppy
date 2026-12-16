# Security profiles — native layout, proofs and defense in depth

Status: design policy and implementation backlog (2026-12-16), not a security certification. Existing G0/NAS/U0/U1/P/L/V/T and Crystal fixed-base seed contracts remain supported. The research proposals that SEAL could replace ASLR and that safe Niron eliminates all attacks are recorded below as hypotheses, not accepted guarantees. The default production policy supersedes conflicting drafts.

## 1. Independent properties

- Reproducible build: fixed source, dependency/toolchain versions, target, flags and controlled environment → identical file bytes; fix timestamps, ordering, paths and seeds. Neither fixed runtime addresses nor PIC alone guarantee reproducibility.
- Runtime semantic determinism: same modeled inputs and scheduling constraints → equivalent observations. Raw addresses, physical timings and independent OS events are not automatically reproduced.
- PIC: code does not rely on a fixed load base; PIE: executable loadable at varying bases. Some PIC is relocation-free; some PIC/PIE uses relocations. MMU is not required for PIC: firmware and loaders can place it in physical RAM. Relocation-free code, link-time relocations and runtime relocations are distinct.
- ASLR: OS/loader mitigation for exploitation of memory-corruption and information leaks; ASLR is not a proof of safety. Never disable it globally or force it off for ordinary userland. A fixed-base image may still have ASLR of stack and other mappings.
- Signed code, independently verified properties and runtime hardening are complementary controls. A valid proof can show only claims in an explicit machine model under assumptions; a signature establishes provenance/integrity against a trust policy, not safety. Neither is generally strictly stronger than or a replacement for ASLR.

## 2. Target profile policy

Keep ISA/OS, output format, runtime/security profile and relocation policy separate rather than overload --target. Proposed syntax, not implemented:
- --target=x86_64-linux --profile=userland --layout=pie (default once validated); same for AArch64 Linux.
- --target=x86_64-windows --profile=userland --layout=relocatable (ASLR-compatible PE).
- --profile=embedded: platform-defined layout; fixed or PIC explicitly selected; no-MMU systems may use PIC but cannot assume OS ASLR.
- --profile=rt: deterministic layout only when required by platform/safety case; fixed opt-in and threat model, not required for WCET.
- --profile=seed: retain small legacy fixed-base canonical artifacts; exceptional bootstrap profile, not a production security claim.
- --profile=unikernel: deferred experimental target, fixed or relocatable according to platform; reduced dependencies may reduce attack surface but drivers, network, isolation and firmware still require validation.
Existing fixed-base toolchain artifacts may be preserved for byte-stable bootstrap; ordinary developer-facing versions should ultimately be hardened, especially parsers of untrusted data. No claim that minimal seed has no usable corruption gadgets or no benefit from ASLR. Code size/latency changes must be measured, not fixed 30–50 B estimates.

## 3. Crystal/backend migration plan

| Component | Action |
|---|---|
| G0 minimal, existing NAS/U0/U1/P/L/V/T | Preserve canonical profiles/wire bytes and existing tests; audit and add hardened variants separately as feasible. |
| Crystal D0/D1, direct and static stubs | Introduce explicit relocation/layout policy in Machine IR; inspect absolute immediates, address-bearing literals and branch fixups. Reported x_template/a_template, 0x400000/0x410000 constants are audit leads, not verified here for every path. |
| x86-64 | Use RIP-relative data and relative control transfers when representable; distinguish integer immediates from addresses; range-check displacements and handle far references explicitly. |
| AArch64 | Use PC-relative branches/literals and ADR/ADRP+ADD where valid; bounds/alignment/carry and relocation validation. |
| ELF userland | Add tested ET_DYN/PIE output with appropriate load segments/entry, PT_GNU_STACK where needed, no writable-executable segment; support truly relocation-free static PIE or bounded supported relocations. No claim default shipped before validation. |
| PE userland | Implement/test valid relocation information where needed, DYNAMIC_BASE, NX_COMPAT and high-entropy VA where appropriate; verify Windows loader and process policies. |
| Core V4/V5/V6 | Keep stable resource/region IDs and relative offsets where allowed by each wire contract. Audit real certificate semantics; no assumption that all address arithmetic disappears. |
| SEAL | Hash canonical on-disk bytes plus relevant mapping/relocation descriptors, target, ABI, security policy; verify actual loaded-image relation where necessary. Signature separate. SipHash-64 is not a digital signature. |
| ECHO | Stable logical IDs, relative region offsets, recorded external values; normalize or model raw addresses at FFI boundary rather than omit information needed for replay. |
| NUC | Optional bundle; PIC and relocation support; no requirement to turn ASLR off. |

Acceptance gates: old canonical files unchanged, new images match reference semantics at multiple bases, validated relocation range and bounds, no unsupported relocation silently accepted, RX/RW separated and stack NX when platform supports, reject malformed headers/offsets, differential tests for x64/ARM64 and real Windows ASLR-compatible execution. Inspect with readelf/objdump or PE parser in development, run repeated launches with ASLR enabled and observe bases (not just headers), compare deterministic file bytes across builds. Explicit fixed opt-in recorded in proof/policy. No globally disabling OS protections in testing.

## 4. Defense map

| Family | Measures and Niron policy |
|---|---|
| Layout | ASLR/PIE default for normal userland once available; stack/heap randomization and KASLR are OS mechanisms. Heap-specific free-list hardening (safe linking etc.) not applicable to a heap-free component, but arena metadata, stack buffers and imported allocators still need safety. |
| Control flow | Stack canaries, CFI, Intel CET (IBT/shadow stack), ARM PAC, SafeStack, return-address protection, Windows CFG: retain supported platform hardening and evaluate support in emitter/ABI. Do not blanket-disable merely because source has no raw pointers; returns, compiler bugs, FFI and indirect dispatch remain relevant. CPU support alone does not enable all mitigations; compiler/OS/loader and metadata may be necessary. |
| Execution | NX/DEP, W^X, separate RX/RW mappings, nonexec stack/data, read-only metadata, execute-only if supported; SMEP/SMAP and kernel protections are OS. Code signing and measured/verified launch are separate from mathematical proofs. |
| Bounds | Checked arrays/slices/strings and arithmetic, proof-directed removal of redundant runtime checks; otherwise explicit Result/check, no unchecked indexing. libc FORTIFY applies only when using libc. ASan/TSan/MSan, fuzzers, canaries, ARM MTE and CHERI are valuable for development and defense-in-depth; absence of raw source pointers does not by itself establish machine memory safety. |
| Types | Linear ownership, path-sensitive initialization, session/capability types, refinement predicates, non-null by construction as appropriate; Erasure removes proven metadata but does not itself prevent type confusion. Unrestricted dependent types not a current priority. |
| Isolation | OS process isolation, seccomp/landlock/pledge as available, least privilege and FFI sandbox. scope/spawn do not imply process separation. KPTI/microkernels are platform choices, unikernel target experimental. |
| Speculation | Retpoline, IBRS, STIBP, LFENCE and hardware mitigations depend on architecture/OS/compiler. Safe code may still have secret-dependent branches/addresses, speculation leaks, timing/cache channels; no blanket claim Spectre v1/v2/v4 or other variants impossible. Constant-time profile and side-channel threat model are separate work. |
| Integrity | Independent checker verifies explicit claims about machine code; digital signature with authenticated keys and policy, build provenance and reproducibility mitigate supply-chain risks but do not prevent all malicious signed code, compromised keys or proof-checker bugs. Do not execute untrusted payload solely because its checksum matches. |

## 5. Threat classes and conditions

These are intended properties, not achievements of current NIR2/seed. No comparative scores of 15/15 vs Rust/Go and no blanket claim of exploit impossibility.
- Use-after-free, double-free, dangling references: require sound lifetime/linear ownership, aliasing and allocation model; arena reuse also checked.
- Heap/stack/arena buffer overflow: No-Heap removes general heap allocator, not out-of-bounds writes. Static bounds or checked access and backend integrity needed.
- Uninitialized use: path-sensitive definite initialization across joins/loops; whole backend preserves.
- Type confusion: sound type representation, validated FFI/serialization and machine lowering.
- Data races: exclusive mutable access, safe synchronization and memory model, including cross-thread/device/FFI behavior.
- Stack exhaustion: bounded call depth, frame/recursion/interrupt/OS stack assumptions; compiled budget verifies only modeled resources.
- OOM: proven program-owned memory upper bound assumes platform supplies reserved resources; OS launch/allocation, external services and physical failure can still fail.
- Deadlock: bounded channels/structured scope do not rule out cyclic waits; requires separate liveness/order proof.
- Leaking children: scoped lifetime, bounded termination/cancellation and explicit join; a nonterminating child may block scope.
- Null: no implicit null in safe interfaces; explicit optional values and FFI check.
- Unhandled errors: linear Result on all reachable paths where supported, not logic correctness or guaranteed handling of external termination.
- Integer overflow: specify semantics separately per operation.
- External/kernel/hardware/side channels/fault injection: outside language-only guarantees; proof checker and signatures do not detect runtime physical faults by default; replay is not fault protection.

## 6. Arithmetic

Preserve NIR1/NIR2 closed existing behavior, including the NIR2 specific contracts (% divisor nonzero, shifts 0–63 and left shift truncates). Current bootstrap wrapping arithmetic is not silently changed. Future safe general surface proposal: strict +, -, * and division/shift only with proven domain/range, otherwise explicitly checked Result; explicit wrapping_add/sub/mul (and wrapping shifts with defined semantics), saturating operations only when requested. Overflow policy in typed IR/wire version, no accidental CPU behavior. Signed overflow, rounding, integer conversion and address extent calculations need distinct contracts. Distinguish intentional modular computation from size/offset overflow. Test boundary cases, differential oracle and checker; no claim runtime checks are universally unnecessary.

## 7. Research hypothesis preserved from submitted design

A separate restricted, closed-world, verified image might deliberately choose a deterministic fixed layout; proposed SEAL + signed execution + capability memory could reduce reliance on randomized address layout for *specific proven memory/control safety properties*. Evaluate against explicit threat assumptions, proof scope, verified linking/loading, FFI and toolchain trust, hardware behavior, and measured cost. FFI can instead be an isolated process/capability boundary; trusted compiler/runtime checker also requires hardening and audit. Fixed layout can simplify certain embedded/WCET analyses but neither implies deterministic execution nor is needed for reproducible builds, hot swap or distributed determinism. Logical offsets/tokens preferable to exposed addresses. Causal scheduling, replay, bounded concurrency, proofs, ABI and network protocols should remain ASLR-compatible; no capability can be manufactured from arbitrary integer/address.
Rejected as normative: "safe Niron does not need ASLR", "SEAL strictly stronger than ASLR", "all 15 attack classes eliminated", "stack canaries/CFI/MTE/sanitizers never necessary", "PIC impossible without MMU", "all FFI and toolchain certified by proof", "bounded entropy mitigates Spectre/fault injection". Retain as research discussion only. General userland policy: **proofs and capabilities complement, not replace, platform hardening; ASLR-compatible output by default, explicit fixed-base for justified special deployments.**

References: [Microsoft exploit protection](https://learn.microsoft.com/en-us/defender-endpoint/exploit-protection-reference), [Microsoft buffer overruns](https://learn.microsoft.com/en-us/windows/win32/SecBP/avoiding-buffer-overruns), [PE format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format), [Linux Spectre mitigations](https://docs.kernel.org/6.12/admin-guide/hw-vuln/spectre.html), [CompCert](https://compcert.org/doc/), [CHERI](https://www.cl.cam.ac.uk/research/security/ctsrd/cheri/).
