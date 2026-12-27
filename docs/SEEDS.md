# G0 platform profiles

These Puppy sources are versioned separately from the preserved Genesis
snapshots. The byte counts include headers. No extra decoder, compression,
overlapping headers or writable executable segment is required.

| Target | Source under bootstrap | Bytes | Reference |
| --- | --- | ---: | --- |
| Linux AMD64 | g0.S | 220 | unchanged |
| Linux AArch64 | g0-arm64.S | 292 | Genesis 376 and 344 |
| Linux RV64I | g0-rv64.S | 304 | first local version 324 |
| Linux RV64IC | g0-rv64.S with RVC=1 | 254 | optional C extension |
| Windows AMD64 | g0-win64.S | 1024 | Genesis 1536 |

All accept upper and lower case hex, space and ASCII 09 through 0d, and
comments from # through LF or EOF. A pending digit survives whitespace
and comments. Complete pairs already written remain visible on failure.
Exit 0 for valid input, 1 for I/O error, 2 for invalid input or a dangling
digit. Discard output on failure. Linux retries EINTR. A closed pipe can
terminate via the default SIGPIPE action. Windows treats ERROR_BROKEN_PIPE
on input as EOF and uses the five original Kernel32 imports.

The ARM and RISC-V loops share read and write using Linux syscall numbers
63 and 64. The pair accumulator starts at 1. Appending two nibbles by
shifting four bits puts this marker at bit 8. The byte store drops it.
On AArch64 the initial state and the successful write share one reset
instruction. LF clears the comment flag and then takes the whitespace path.
On RISC-V the unsigned offset from TAB must be below 5 and the offset
from folded A must be at most 5. They share the same bound. The existing
read number 63 separates the disjoint accumulator ranges 16–31 and
256–511 after a shift. Clearing bit 5 after subtracting 48 folds a–f
onto A–F. Bytes below 48 still compare out of range as unsigned values.
These changes reduce the previous 296/312/260 bytes to 292/304/254.

Both have a 16-byte stack slot, ELF64 headers ending at offset 120 and
one RX segment. The optional compressed RISC-V encoding retains RV64I as
a separate profile. On Windows the PE header and one RX section each
occupy 512 bytes. The import tables and code share that section with
normal RVA directories and separate lookup and address tables.
The Win64 stack frame is 56 bytes. These are fixed-address seeds.
No global minimum is claimed.

## Audit

Run from the Puppy root. GNU tools are independent checks of the HEX.
The test files specify the exact assembly and linking options.

- Linux AMD64 uses python3 tests/g0.py and tests/g0-layout.py.
- A native ARM64 Linux runner uses python3 tests/g0.py --native-arm.
- With cross binutils and QEMU use python3 tests/g0.py --arm qemu-aarch64
  and python3 tests/rv64.py. Use python3 tests/portable_io.py with
  Unicorn 2.1.4 for syscall injection and varied initial registers.
- Run tests/win64.py on Linux for assembly and on Windows for execution.

These are seed checks. A complete native cross-platform bootstrap still
requires NAS, Rung, Pilot, Core and the later tools for the target.
