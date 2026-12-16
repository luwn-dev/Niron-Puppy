# Crystal streaming ELF G1d.6b

Native Linux x86-64 host, 1396-byte executable. Generates Linux x86-64 and
AArch64 ELF64 with computed placement rather than fixed section addresses.
The old ELF/PE writers remain unchanged. No mandatory external tool or heap.
Explicit stack frame 4608 bytes, maximum two return addresses (16 bytes).
Uses a 4096-byte transfer buffer independent of payload size.

Input: six little-endian u64 words: selector (ASCII x=120 / a=97), maximum
page-rounded image span in bytes, code length, read-only length, initialized
writable length, zero-fill length. Then code, read-only bytes, initialized
writable bytes; exact EOF required. Code and RO lengths nonzero, writable
total nonzero; ARM64 code divisible by four. All length/alignment arithmetic
checked before output, including u64 overflow. The user budget limits the
page-rounded mapped image span (including gaps, excluding OS stack/kernel
and payload runtime stack). A conservative portable virtual address cap
keeps image below 2^39 at base 0x400000; OS/ABI limits may be lower.
No old 4000/4096-byte payload cap. No input-sized memory allocations.

ELF has RX/R/RW PT_LOAD with offsets derived from actual sizes, aligned to
4 KiB on x86-64 or 64 KiB on ARM64, and explicit RW non-executable
PT_GNU_STACK. No section-header table in this minimal executable. BSS uses
p_memsz > p_filesz, not file bytes. Entry passes RO/RW bases through
RDI/RSI or X0/X1, calls payload, exits with its return value. The payload
must obey the target ABI. Base-address literals in the stub are patched
automatically; the payload itself has no arbitrary relocations yet.
Not PIE/ASLR, not general symbol linking, not a proof of payload safety.

Codes: 0 success, 1 I/O error (default SIGPIPE can terminate), 2 invalid
input, 3 capacity/overflow. **Output must be staged and discarded unless
the process exits 0.** Streaming can produce a prefix on malformed/trailing
input or I/O failure; this differs from the old in-memory writer.

Bootstrap via G0 and NAS0; .S independent audit. Test script checks
byte-for-byte bootstrap, large code and RO, 16 MiB zero-fill, precise
budgets, deterministic output, Linux x86-64 execution and ARM64 CI.
Windows still uses the previous bounded PE writer with ABS64 support.
The independent layout planner uses the same alignment formula but is
not an invoked dependency of this writer. Generic symbol and relocation
streams and PE layout are subsequent work.
