# Crystal format writer G1d.1

Native Linux x86-64 packer, 2407-byte executable. Generates deterministic flat
ELF64 (x86-64/AArch64 Linux) or PE32+ (Windows x86-64) directly from a bounded
raw payload. No external linker or compiler is required for generating output.
This is a minimal executable writer, not a general object linker.

Input: one ASCII byte selecting target (x = Linux x86-64, a = Linux ARM64,
w = Windows x86-64), immediately followed by 1..65500 raw bytes. AArch64
payload length must be divisible by 4. Payload is a function at offset zero
returning integer exit status via EAX or W0, following the target ABI. A
target-specific entry stub calls it and exits using syscall or Kernel32
ExitProcess. The payload must return normally and preserve required ABI
registers/stack; this packer does not verify its instructions or No-Heap
behavior. Windows stub reserves 32 bytes shadow space and aligns RSP.

ELF: single RX PT_LOAD segment, fixed base 0x400000; program length computed
from payload, 4 KiB alignment (x86) or 64 KiB (AArch64). PE: fixed preferred
base 0x140000000, RX .text, RW .idata, 512-byte file alignment, 4 KiB section
alignment, import table and IAT for Kernel32 ExitProcess. PE .text raw size, virtual size, .idata file offset and adjacent virtual RVA, image size, entry-stub call displacement and import addresses are calculated from payload. Timestamp
zero. PE does not implement relocations/ASLR/unwind/TLS; Linux does not
implement writable data or dynamic linking. No arbitrary symbols/imports or
object linking yet. AArch64 Windows and native packer hosts other than Linux
x86-64 remain pending.

The packer reserves 66032 bytes stack and uses at most one 8-byte return
address. No dynamic allocation, no recursion. Return codes: 0 success;
1 I/O error (default SIGPIPE may terminate), 2 invalid format/empty payload,
3 capacity overflow. Input validation happens before output starts. OS
loader memory and generated program's own stack are separate.

## Bootstrap and compile

With G0 seed, NAS0, NAS1 and NAS2 already materialized, from repo root:

```sh
./nas2 < crystal/formats/x86_64-linux.nas2 > pack.nas1 &&
./nas1 < pack.nas1 > pack.nas0 &&
./nas0 < pack.nas0 > crystal-pack &&
chmod +x crystal-pack
./nas2 < examples/return42-x64.nas2 > code.nas1 &&
./nas1 < code.nas1 > code.nas0 &&
./nas0 < code.nas0 > code.bin
(printf x; cat code.bin) | ./crystal-pack > app
chmod +x app
./app
echo $?
(printf w; cat code.bin) | ./crystal-pack > app.exe
```

Use examples/return42-a64.nas2 and selector a for ARM64 Linux. Payload sources
contain no manually written executable headers. The canonical packer .nas2
source includes symbolic control flow and literal templates. It is assembled
through Genesis and compared byte-for-byte against the audited .hex image;
initial image development used GNU as, which is not a bootstrap dependency.

Independent tests: python tests/test_g1d.py on Linux x86-64; cross-platform
CI transfers generated executables and runs them on ARM64 Linux and Windows.
Only Linux x86-64 execution was locally available at implementation time.
SHA-256: 772b9b993a151c30526b7310c08994ada3be17ef44eb4ea6f14364b6e7521069.

The [NAS3 memory stage](../../genesis/nas3/README.md) adds base+offset loads/stores. Remaining work: full relocations (including ARM64 branches), data segments, object linking and native hosts.
