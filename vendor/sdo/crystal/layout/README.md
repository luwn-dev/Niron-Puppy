# Crystal layout G1d.6a

Native Linux x86-64 streaming linear placement: 327-byte ELF, 16-byte explicit
stack frame plus one 8-byte return address. No heap, recursion or fixed table
of objects. Input: u64 little-endian byte budget, followed by (u64 size, u64
alignment) records until EOF. Alignment must be a nonzero power of two.
Output: one u64 relative offset per record, followed by u64 final extent.
Alignment is relative to an appropriately aligned region base. Zero-size
objects are permitted and do not acquire a unique byte. No overlap/reuse
optimization: this is deterministic sequential placement, not 4D ownership.

Checks addition overflow, power-of-two alignment, exact records and budget
before emitting each offset. Code 0 success, 1 I/O error (default SIGPIPE
may terminate), 2 malformed input, 3 arithmetic/budget overflow.
**Output is provisional until exit 0**; a later invalid record can leave
an output prefix. Consumers must stage/validate output before committing.
There is no intrinsic count cap; caller must impose finite input/time budget
when required. Space constant, time proportional to number of records.

Canonical machine source .nas0 reproduces the .hex image with NAS0 after G0
materialization; .S is an independent assembler audit. Tests process 150000
objects, exact limits, alignments, malformed records and unsigned overflow.
This stage is not yet a symbol resolver or a causal memory planner.

Compact revision: 361 -> 327 bytes, unchanged 24-byte maximum explicit stack including return address. Short byte-count and status register writes rely only on initialized bounded Linux syscall arguments/results, not initial register values. All overflow, alignment, short read/write and EINTR checks retained. See docs/MANIFEST_AUDIT.md.
