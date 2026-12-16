# NAS Unified

One native Linux x86-64 ELF, 3536 bytes, versus 4701 bytes for the four
compact standalone stages. With G0 Minimal the chain is 3786 bytes.
No heap, libc, dynamic loader or external assembler required after initial
materialization. Fixed explicit stack reservation 139296 bytes plus at most
24 bytes of nested call/push scratch (not total RSS or initial OS stack).
Original stages remain available.

```sh
./g0 < unified/x86_64-linux.hex > nas
chmod +x nas
./nas a < examples/memory42-x64.nas3 > machine.bin
./nas 0 < unified/x86_64-linux.nas0 > nas-rebuilt
cmp nas nas-rebuilt
```

Exactly one mode argument: 0,1,2,3 preserve the respective standalone
input/output formats; a composes NAS3 → NAS2 → NAS1 → NAS0 and emits
flat bytes. Input/output via stdin/stdout. Status 0 success, 1 I/O,
2 invalid, 3 limit. All intermediate 64 KiB limits and symbol/operand
rules retained. Full composition checks each stage before proceeding;
no output until final success (I/O failure may leave a prefix).
Internal buffers are reused; intermediate text still exists.
No claim of equivalent intermediate pipe failure timing.

CI run [46371025758](https://github.com/LuwnFM/Niron-Genesis/actions/runs/46371025758):
1273 input scenarios checked against each stage and full composition;
seven-run median at 128/512 mixed instruction groups: standalone
1.7219/3.1147 ms, unified 0.7407/1.9471 ms. Includes process startup and
pipe I/O; no universal speedup claim. See docs/UNIFIED_MODEL.md.
