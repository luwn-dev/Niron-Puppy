# Core T2 — checked dynamic packed writes

Native Linux x86-64 generator: 725-byte ELF, 160-byte explicit stack, no
calls, heap or input-sized buffer. SHA-256:
2a9edd2678a70653a7df229a539eb31c58040b4c00f0cf6a215cde2966b03d03.
Canonical NAS0 and independent .S audit. Request is the same 41-byte
descriptor as T1 (target, matching nonzero domain IDs, N, W, exact extent).
The generated leaf is 108 bytes on either x64 ABI and 112 on AArch64,
including the latter's count literal. No explicit runtime stack.

Trusted ABI: (writable base, unsigned position, unsigned value) -> status 0.
The caller/lowering must supply a live, writable, non-wrapping region of
the descriptor's extent and **exclusive ownership of all physical bytes
touched** for the entire operation. The generator does not yet verify
that ownership against Core V0 or a CFG; matching descriptor IDs are
not proof of provenance. The native base address is an internal ABI
argument, not a user-visible pointer type.

Before any access, trap if position >= N, or W < 64 and value >= 2^W.
Then update exactly W bits at offset position*W, preserving every
neighboring bit and final byte padding. No load or store outside the
logical byte extent. No type/domain tags, ownership counters or proof
metadata in the result. N and W are semantic address/bounds constants.
ARM64 literal requires eight-byte function alignment. The operation
is bit-by-bit read-modify-write, not atomic and not crash-transactional.
Two different logical indices may share a physical byte: they MUST NOT
be assigned concurrently to separate writers under this implementation.
Concurrent read/write of the same byte also requires ordering. Future
split/lens proofs must reason about physical byte footprints or select
a separately proved atomic lowering, not just disjoint logical indices.

Exit 0 generator success, 1 I/O, 2 invalid descriptor, 3 arithmetic
overflow. No output for invalid descriptor or overflow. On I/O failure
discard any partial output. Runtime invalid input traps (UD2/BRK) before
the first store. This is a restricted machine primitive, not a general
safe-source write lowering. Neither T1 nor T2 can certify arbitrary
external ABI pointers.
