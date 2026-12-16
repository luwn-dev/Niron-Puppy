# Crystal G1d.5 — bounded static image writer

An independent 3548-byte Linux x86-64 native stage. The previous flat writer
remains unchanged. The new writer accepts a single binary image manifest via
stdin and emits a fixed-base executable via stdout. No allocator, linker,
compiler, recursion or libc is required at runtime. Explicit stack frame:
163840 bytes; no calls. The OS initial stack is excluded. Bootstrap through
G0/NAS2/NAS1/NAS0 from x86_64-linux.nas2; the .S file is an independent audit
source. SHA-256: 84ac553deed5ba141ba7f209406ca4359a41fd373864f16da4a7165c401384f3.

## Binary manifest (little endian)

Header: u8 target ('x' Linux x86-64, 'a' Linux AArch64, 'w' Windows x64),
u16 code length, u16 read-only length, u16 initialized data length,
u16 zero-fill length, u16 relocation count. Then code, read-only data,
initialized data, and relocation records in that order. Exact input length
required; no trailing bytes. Code length 1..4000 (ARM64 divisible by 4),
read-only length 1..4096, initialized plus zero-fill length 1..4096,
0..256 relocations. Maximum manifest 14251 bytes. The data region begins with
initialized bytes followed by zero-fill bytes. Align individual objects
within the region as required; the writer does not infer layouts.

Each relocation is eight bytes: u8 source section, u8 target section,
u16 source offset, u16 target offset, u16 reserved=0. Section IDs:
0 = payload code (excluding generated entry stub), 1 = read-only data,
2 = writable region (initialized data plus zero-fill for targets).
The relocation overwrites eight initialized bytes with the target virtual
address, little endian. Target offset must identify an actual byte in its
region, not one-past-end. Source records must be ordered by section then
offset, with no overlapping eight-byte fields; writes into zero-fill are
rejected. All bounds and records are checked before any output is emitted.
This is a fixed-base ABS64 relocation scheme, not ELF/COFF object linking,
dynamic relocation, PIE or ASLR. Raw code is trusted; its instruction safety
and ownership are not proved by the writer.

## Target mapping

| Region | Linux x86-64 / AArch64 | Windows x64 |
|---|---|---|
| Code | RX PT_LOAD; .text at 0x4000e8 | RX .text RVA 0x1000 |
| Read-only data | R PT_LOAD; .rodata at 0x410000 | R .rdata RVA 0x2000 |
| Writable data | RW PT_LOAD; .data at 0x420000 | RW .data RVA 0x3000 |
| Zero-fill | .bss SHT_NOBITS; RW segment tail | zero-initialized .data tail |
| Imports | none | RW .idata RVA 0x4000; ExitProcess |

Linux uses 64 KiB segment alignment, which leaves padding in files, and
real ELF section headers. Windows PE uses 4 KiB section alignment,
512-byte file alignment and fixed image base 0x140000000. PE zero-fill is
represented in .data (including raw padding where applicable), not a separate
named section. No writable-executable section is emitted. PE has no unwind
or base relocation directory; code must follow the target ABI. Both targets
are limited to little endian. OS page granularity may make mapped padding
accessible; the logical region sizes are the manifest contract.

Entry stub passes read-only and writable region bases as its first two
arguments (RDI/RSI for SysV, RCX/RDX for Windows, X0/X1 for AArch64).
The payload returns its exit status in EAX or W0 and must preserve ABI
nonvolatile registers and stack. Exit status of the writer itself: 0 success,
1 I/O error (default SIGPIPE may terminate), 2 invalid manifest or relocation,
3 capacity exceeded. I/O error may leave partial output.

## Verification

Run python tests/test_g1d_static.py --output /tmp/crystal-output on Linux x64.
Python, GNU as and objcopy are independent test/audit tools, not dependencies
of the native writer. The test assembles the writer using Genesis and compares
its bytes to the machine image and the independent GNU as audit. It generates
static42 examples for all three targets, using a relocated pointer to read 19
from read-only storage, adding initialized 23 and the initial zero-filled
slot, then writing/reading 42. CI transfers and runs the generated programs.

Remaining: automatic symbol-to-manifest lowering, general relocations and
section placement, static memory proofs in Core, native Windows/ARM64 hosts.
