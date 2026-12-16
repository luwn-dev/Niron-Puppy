# NiCE-Fusion L1 · native module layout

The Linux x86-64 executable converts an indexed bundle of independently
generated flat modules into a [NiCE-Fusion L0](../link/README.md) manifest.
It is 1219 bytes and uses a fixed 4288-byte explicit frame plus 8 bytes
of call scratch. L1 and L0 use no heap or external runtime. The SHA-256
is `530923fc7a5141fdea140e0e82622bde703b2377e4415040299e040998311b6a`.

## Module bundle v1

All integers are little-endian unsigned 64-bit values. Tables and bytes
follow one another without alignment in the file:

| Record | Fields in order |
|---|---|
| Signature | Eight literal bytes `4e 49 52 4f 4e 4d 31 00` (`NIRONM1` and NUL) |
| Header | Maximum output bytes, load base, module count, symbol count, relocation count |
| Module directory | One row per module: byte size, alignment, symbol count, relocation count |
| Symbol table | Module-relative byte offsets, grouped in module order |
| Relocation table | Module-relative patch offset, global zero-based symbol index, L0 relocation kind. Grouped in module order and sorted within each module by patch offset |
| Payload | Unpadded bytes of each module, concatenated in directory order |

Alignments are nonzero powers of two and apply to absolute load addresses.
L1 inserts zero padding and includes it in the configured output budget.
Empty modules and symbol offsets at the end of a module are valid.
A relocation field must fit wholly in its module and cannot overlap
another field. A symbol index counts all symbol rows in order, so it
can reference earlier or later modules. The producer resolves names
and assigns indices before packaging. L0 checks branch alignment
and displacement range and applies the relocations.

L1 requires an immutable seekable input file on stdin. It validates
file length, module layout and record structure before writing. Further
passes emit symbols, relocations and payload using bounded scratch.
There is no fixed 64 KiB, 256-symbol or module-count cap. File boundaries
are limited by signed Linux file offsets and the output by the explicit
budget and checked address arithmetic. Do not modify the input during
execution. Status 0/1/2/3 means success/I/O/invalid/limit. Discard any
partial output on failure.

## Native composition

Use a materialized G0 to obtain both executables. A producer creates
`modules.bin` using the protocol above.

```sh
./g0 < fusion/modules/x86_64-linux.hex > nice-layout &&
./g0 < fusion/link/x86_64-linux.hex > nice-link &&
chmod +x nice-layout nice-link
./nice-layout < modules.bin > l0-manifest.bin &&
./nice-link < l0-manifest.bin > image.bin
```

The intermediate file is seekable for L0. The resulting image is flat.
Crystal remains responsible for executable formats and platform ABI.
[P0](../producer/README.md) provides experimental name resolution into this
bundle. The Crystal IR emitter and native L1 hosts beyond Linux x86-64
remain future work. Python is used only as a test oracle in this
profile.
