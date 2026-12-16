# Genesis G0 Fast

Optional buffered Linux x86-64 HEX decoder. 319-byte ELF including
120 bytes of headers. SHA-256:
7432a2cc718c5a24b08b5b8117c1cbda2a6a31ebcf2dcfbdb1b376179fd1ada2.

The minimal trusted seed remains 250 bytes. It can materialize Fast
directly from its HEX image; Fast reproduces either variant and other
target images. NAS0 reproduction and independent .S audit are tested.
No assembler, Python, libc, dynamic allocation or dynamic linker needed
after initial materialization.

Same strict grammar, status codes, case-insensitive digits, ASCII
whitespace, LF-delimited # comments and dangling-nibble rejection as G0.
Read up to 4096 bytes into one fixed stack buffer, decode in place (the
output cursor never overtakes the already consumed input cursor), then
write the decoded prefix. Nibble and comment state persist across reads.
Each read yields at most 2048 output bytes, even with a pending nibble.
Exact explicit stack reservation: 4096 bytes, no calls.
Retry EINTR, consume positive short reads/writes, reject zero write.
On invalid input flush the valid decoded prefix before reporting status
2 (if the flush fails, status 1). As before discard output on error.
Linux default SIGPIPE can terminate. Buffered read-ahead can consume
more input before failure and change output timing/error interleavings:
the same grammar and byte result is guaranteed for finite successful
I/O streams, not identical syscall traces or interactive timing.
Use Minimal when byte-at-a-time I/O is required.

```sh
./seed < genesis/fast/x86_64-linux.hex > seed-fast
chmod +x seed-fast
./seed-fast < genesis/seed/x86_64-linux.hex > seed-rebuilt
cmp seed seed-rebuilt
```

Historical microbenchmark (255/344-byte revisions) (subprocess pipe, verified equal bytes, wall-clock
medians; 9 runs at 16 KiB, 5 at 1 MiB):

| Decoded size | Minimal | Fast |
|---|---:|---:|
| 16 KiB | 16.714 ms | 0.434 ms |
| 1 MiB | 909.921 ms | 8.101 ms |

Not a universal throughput guarantee. The current Fast revision uses LODSB/STOSB and byte state operations. ARM64 and Windows Fast variants
are not implemented. See tests/test_seed_fast.py for regressions and
optional reproducible benchmark.
