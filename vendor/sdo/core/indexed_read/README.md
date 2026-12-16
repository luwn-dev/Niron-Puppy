# Core T1 — checked dynamic read from a packed immutable topos

670-byte native Linux x86-64 generator; SHA-256:
a1a8d67ecee447dbaa33cdc4d0c12ad7f05cd4e66d06c6a17c55246d11483a0c.
144-byte explicit stack, no calls, heap or input-sized buffer. G0/NAS0
reproduce the native image (28 symbolic fixups); .S is an independent
audit source. The generated accessor is 82 bytes on either x64 ABI and
88 bytes on AArch64, including a constant literal. It uses no explicit
runtime stack or allocation and returns a u64 register value containing
exactly W significant bits.

## Request

Exactly 41 bytes: u8 target ('x' SysV x86-64, 'w' Windows x64, 'a' AAPCS64),
then five little-endian u64 fields: topos domain ID, position-index domain
ID, element count N, element width W, packed storage extent in bytes.

Both domain IDs must match and be nonzero. N >= 1, W in 1..64.
N*W must fit u64; extent must equal ceil(N*W/8).
This checks a limited descriptor contract, not the authenticity of arbitrary
compiler-generated domain IDs. Those IDs are compile-time only. T0 supplies
packed bits<W> data; T1 accepts an immutable array of those values indexed
by index<N>. It does not yet support writable or nested topos, index-typed
elements, or a full ownership proof.

## Generated function

Trusted ABI: (immutable region base, unsigned position) -> u64. The
base is a machine address supplied only by the trusted caller/lowering,
not a Niron pointer value. The caller must guarantee a live readable
region of at least the checked extent and a valid, non-wrapping machine
address range for that region. A forged raw ABI pointer is outside the
safe contract. The input position is checked unsigned against N before
any memory access; invalid input traps (UD2 or BRK). At the source level
an already proved index<N> will eventually allow elimination of this check;
T1 retains it as external-input validation.

The accessor starts at bit (position+1)*W-1 and extracts W bits in reverse
order, loading only the containing byte at each step. The result is built
by shifts and OR; no byte outside the logical extent is required. With
position<N and the checked product, all offset arithmetic fits u64.
No type tags, ownership counters, domain IDs or certificate tables are
stored in the output or needed at runtime. N and W survive only as
semantic instruction constants/literal required for address calculation
and external bounds checking. The 64-bit ABI registers do not imply
64-bit stored indices. The caller's ABI frame and loader are outside
the accessor's explicit-stack count.

Generated code is directly emitted, never parsed as text. It uses only
volatile registers, no calls, restores no stack because it never modifies
SP. ARM64 code requires 4-byte instruction alignment; use 8-byte function
alignment for the embedded u64 count literal. This is a conservative
bit-by-bit implementation for correctness, not a throughput-optimized
packed load.

Exit 0 success, 1 I/O error (default SIGPIPE may terminate), 2 invalid
descriptor/length, 3 arithmetic overflow. No stdout on invalid requests
or capacity errors. I/O failure may leave partial output.

Tests independently assemble the generated accessors for all 64 widths
on all three target ABIs, compare x64 full u64 results across packed
byte boundaries, check malformed descriptors and external bounds trap,
and run generated static examples on Linux x86-64, Linux ARM64 and
Windows x64. No claim that general safe Niron source lowering exists yet.
