# Genesis G0 — HEX seed

G0 is an auditable native streaming decoder, not a Niron compiler or symbolic assembler. It decodes two hexadecimal digits into a byte, ignoring ASCII whitespace (09–0D and 20) and comments beginning with # until LF or EOF. Hex digits are case insensitive. stdin/stdout are byte streams; use file redirection. Exit: 0 complete, 1 I/O error (Linux default SIGPIPE can also terminate), 2 invalid character or dangling nibble. On error, already-emitted bytes are not rolled back; discard the output. No heap allocation by seed code; one byte buffer, two parser state registers, 8 bytes persistent stack reservation plus 8 transient bytes on x86-64 Linux, 16 bytes explicit stack reservation on AArch64 Linux; 88 bytes on Windows for local state, ABI alignment, shadow space and arguments. OS/loader/API memory is outside this count. Windows PE declares a bounded stack reserve and standard default process heap metadata; the seed does not allocate from it.

The .hex files contain complete native executables, including ELF or PE headers. The companion .S files are readable audit descriptions, not build dependencies. Initial materialization may use any independently trusted byte writer (or manual hex editor). After that the seed itself materializes its own image or any target image.

| Target | Bytes | SHA-256 | Initial validation |
|---|---:|---|---|
| x86_64-linux | 250 | eb9f177e2a6cfb67a8fa728291050bd6f4af5752e5b7b0951b7e22ffc417efaf | Executed locally, all 256 byte values and self reproduction |
| aarch64-linux | 376 | f43507934d4a7772cc5f7ba89eb0f0c8ee656b2ea036c549052a7f0126841395 | Native Linux ARM64 CI |
| x86_64-windows | 1536 | 6093b2c2663feab20c26243a669e361c95228d3014b308665266382216085c20 | Native Windows x64 CI |

Windows uses documented Kernel32 APIs, not fixed syscall numbers. The initial PE is fixed-base, without unwind metadata; it is an experimental bootstrap, not a hardened production executable. Use cmd.exe for binary redirection, not a PowerShell text pipeline.

Initial materialization (optional audit tool):
```sh
python3 -c "from pathlib import Path; Path('seed').write_bytes(bytes.fromhex(Path('genesis/seed/x86_64-linux.hex').read_text()))"
chmod +x seed
./seed < genesis/seed/x86_64-linux.hex > seed-next
chmod +x seed-next
cmp seed seed-next
```
Windows (cmd.exe after materialization):
```bat
seed.exe < genesis\seed\x86_64-windows.hex > seed-next.exe
fc /b seed.exe seed-next.exe
```

Audit on Linux with GNU as/objcopy and optional clang/LLD:
```sh
as --64 -o seed.o genesis/seed/x86_64-linux.S
objcopy -O binary -j .text seed.o seed
as --64 -o win.o genesis/seed/x86_64-windows.S
objcopy -O binary -j .text win.o seed.exe
clang --target=aarch64-linux-gnu -c genesis/seed/aarch64-linux.S -o arm.o
ld.lld -m aarch64elf --oformat=binary -o arm-seed arm.o
```

G1 next: seed assembles a small symbolic label/relocation assembler. Hex self-reproduction is only the first bootstrap gate, not self-hosting of the language.

The compact x64 revision preserves the strict grammar, error statuses, EINTR retries, short-write rejection and self-materialization. Historical revisions: 331 and 255 bytes. Current: 250 bytes (120 ELF headers, 130 instruction bytes). No overlapping ELF header fields or reliance on initial register values. See [size comparison and regression audit](../../docs/BENCHMARKS.md).

For bulk decoding on Linux x86-64 use optional [G0 Fast](../fast/README.md), 319-byte image, 4096-byte fixed in-place buffer. Minimal G0 stays the trusted initial seed. The two variants differ in read-ahead/output timing, not the strict grammar.

Optional [SIMD](../simd/README.md) variant for dense HEX streams: 628 bytes, baseline SSE2.


An optional [242-byte x64 research candidate](experimental/README.md) is audited separately; it does not change the canonical seed or release pins.

## Experimental HEX+LF profile (not canonical)

[Source](experimental/hex-lf-x86_64-linux.S) · [HEX](experimental/hex-lf-x86_64-linux.hex) · [test](../../tests/test_seed_hex_lf.py).

222 bytes, SHA-256 `4bbab032342907956c9dbea1156567374d92fadaf436928835b7722589fbe712`.
Accepts only ASCII HEX digits and LF (including LF between nibbles); all other bytes, comments, spaces and CR are rejected with status 2. The independent 250-byte canonical seed and 242-byte full-grammar candidate stay unchanged. Standard 120-byte ELF headers, no overlap, no heap, byte-at-a-time I/O. Audit: 1170 oracle cases, self reproduction and /dev/full write failure. No universal minimality or speed claim.

Local AMD EPYC 9V74 virtualized Linux, median of three subprocess pipe runs, equal decoded bytes, decimal MB/s of HEX input:

| Profile | Native bytes | I/O buffer | 128 KiB input | 2 MiB input |
|---|---:|---|---:|---:|
| Canonical G0 | 250 | 1 B | 1.76 | 2.89 |
| HEX+LF | 222 | 1 B | 3.12 | 2.92 |
| Fast | 319 | 4096 B, stack, in-place | 78.83 | 138.56 |
| SIMD (SSE2) | 628 | 4096 B, stack, in-place | 148.23 | 414.71 |

Reproduce with the test script's optional `--benchmark` argument and the four native executable paths. This includes process/pipe overhead; not an in-memory codec benchmark. The reduced grammar does not materially improve bulk throughput here; use Fast/SIMD where appropriate.

Only canonical G0 is the trusted bootstrap seed. Fast and SIMD are optional bulk decoders, not required bootstrap stages. The reported throughput is ASCII HEX input bytes per second, including subprocess/pipe overhead; decoded output is half that rate. These numbers do not establish parity with Zstd on arbitrary input.
