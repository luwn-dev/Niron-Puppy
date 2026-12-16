# Crystal B0/E0 — native fixed-base ELF bridge

Linux x86-64 host; ELF64 targets Linux x86-64 (`x`) and AArch64 (`a`).
1816-byte ELF, explicit 4352-byte frame plus at most 16 bytes of nested return addresses. No heap, libc, recursion or input-sized memory allocations. SHA-256 `4e9646954c0685206101ca7e98e6c0703686478d9188fa31db904bce8227b1d3`. Canonical NAS0/HEX and independent assembly audit.

B0 binds the code base to the existing [streaming ELF writer](../stream_elf/README.md) (G1d.6b): 0x400142 x86-64 or 0x400148 AArch64. All input files are immutable, seekable, and distinct from output. All integers little-endian u64. Status 0/1/2/3 = success/I/O/invalid/limit. Discard partial output on any failure.

| Invocation | fd 0 | fd 3 | fd 4 | Output |
|---|---|---|---|---|
| `binder e x` (E0) | D1 machine-code leaf | Original D1 binary IR | Exactly one u64 image budget | NIRONP1, two named modules |
| `binder p x` (B0 prepare) | NIRONP1, base zero or correct | — | — | NIRONP1 with bound code base |
| `binder f x` (B0 finish) | L0 manifest | Linked RX bytes | Section request | G1d.6b stream request |

Substitute `a` for ARM64. E0 expects D1 to have returned success on that same IR, checks the selector and machine length (1..65500, ARM multiple of 4), and emits a fixed ABI caller at module 0 offset zero plus the D1 leaf at aligned module 1 with named REL32 or BL relocation. It is an emitter for the closed u64 D1 subset, not a general SDO IR frontend or arbitrary verified multi-function lowering. The caller aligns the SysV stack or saves/restores AArch64 LR. B0 prepare requires a nonempty first module and alignment compatible with the payload base; entry must be at its offset zero. P2/P1/L1/L0 validate the remaining named-bundle structure, names and relocations.

Section request: three u64 (RO length, initialized RW length, BSS length), then exactly RO and RW bytes. RO and total writable extent must be nonzero. BSS occupies mapped memory, not file bytes. B0 finish checks manifest table/file extents, expected base, linked byte length, target alignment, section file length, overflow and the same page-rounded image budget and address cap as G1d.6b before emission. It assumes the linked file came from successful L0 processing of that exact manifest; length checks are not authentication or a proof of arbitrary machine-code provenance. Relocations in this version remain within RX; RO/RW are supplied separately and accessed through ABI base registers. No cross-section symbol resolution, PE, PIE/ASLR, or general ownership proof.

## Offline compilation

After materializing G0, supply binary D1 IR, an eight-byte image budget and a section request. The script uses native stages and POSIX shell/GNU file utilities only, no Python, C, Rust, external assembler/linker or network. A private staging directory is on the output filesystem; all stages must succeed before the final rename. Existing output is preserved on failure. Inputs and tool images must not change during execution.

```sh
sh crystal/binder/compile.sh ir x ./g0 expression.ir budget.bin sections.bin app
./app
# Named raw modules (budget already in NIRONP1):
sh crystal/binder/compile.sh named x ./g0 modules.bin - sections.bin app
```

D1 → B0/E0 → P2 → P1 → L1 → L0 → B0 finish → streaming ELF.
For already generated named machine modules, use prepare rather than E0. This latter mode is a trusted binary-tooling path, not safe Niron source. The build tool's static frame bounds do not prove the generated application's complete memory budget or its 4D/6D laws. The current IR supports only D1's pure closed u64 subset, and the original P0 integration test remains independent.

Tests: `python3 tests/test_crystal_binder.py --output /tmp/crystal-output`; native ARM64 artifact execution via `--execute-arm`. Python constructs independent fixtures and checks exact output, but does not drive production linking or packing.
