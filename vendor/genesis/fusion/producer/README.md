# NiCE-Fusion P0 — experimental native named-module producer

Linux x86-64 host; flat payloads may target any ISA already supported by L0.
P0 translates named module records into the indexed NIRONM1 contract.
Crystal still needs to emit the input from verified IR and own executable formats and ABI.

## NIRONP1 input contract (draft v1)

Immutable seekable file on stdin, distinct output. All integers little-endian u64. No padding between records.

| Record | Layout |
|---|---|
| Signature | Eight bytes `NIRONP1\0` |
| Header | max output bytes, load base, module count, symbol count, relocation count |
| Module directory | size, alignment, symbol count, relocation count (32 bytes per module) |
| Named symbols | local byte offset, 32-byte name (40 bytes per record) |
| Named relocations | local patch offset, 32-byte name, L0 kind (48 bytes per record) |
| Payload | concatenated raw module bytes |

Names are case-sensitive 1–32 ASCII characters from `[A-Za-z0-9_.]`, zero-padded if shorter. Definitions must be unique globally. Module order defines symbol indices; forward/backward references allowed. Names are erased from output. Grouping by module, power-of-two alignment, module sizes, relocation intervals, budget and displacement are validated by [L1](../modules/README.md)/[L0](../link/README.md).
P0 checks its own table extents, name encoding, unique definitions, unresolved references and relocation kind. P0 is not a full bundle validator.

## Native path

From the repository root with an audited G0 executable:

```sh
./g0 < fusion/producer/x86_64-linux.hex > nice-producer &&
./g0 < fusion/modules/x86_64-linux.hex > nice-layout &&
./g0 < fusion/link/x86_64-linux.hex > nice-link &&
chmod +x nice-producer nice-layout nice-link
./nice-producer < named.bin > modules.bin &&
./nice-layout < modules.bin > l0-manifest.bin &&
./nice-link < l0-manifest.bin > image.bin
```

Publish only after all three succeed using temporary files; discard partial output on failure. Do not pipe between the seekable-input stages.
Status 0 success, 1 I/O, 2 invalid, 3 arithmetic/file-offset limit.
Explicit 4352-byte stack frame, at most 16 bytes call scratch (excluding initial kernel stack). No heap, libc, external compiler or external runtime after materialization. ELF size 952 B. SHA-256 `ccc05466ca3625524e3918a9965b73e12eb857a31ee79a4b9d15291ec3298850`.

## Limits and next step

- O(S² + R*S) name comparisons for S symbols and R relocations; auditable baseline only. No fixed 256-symbol/64 KiB cap in record translation. Signed file-offset limits and disk/time budget remain.
- Fixed-width names, no weak/import rules beyond literal qualified names. No general object reader, addends, executable writer or Crystal integration yet.
- Input must remain unchanged across passes; no authentication or protection against concurrent modification.
- Canonical NAS0, HEX and readable assembly are available. Native reproduction and independent GNU assembler audit are checked by the regression test.
- Next: bounded-work disk-indexed or sorted name table, real Crystal emitter; preserve L0/L1 contracts.

## Tests

`python3 tests/test_fusion_producer.py` on Linux x86-64. Python, GNU as and objcopy are independent test oracles only. The fixture ELF writer is not Crystal.

[P1 indexed profile](indexed/README.md) is the optional checked sorted-index variant. P0 remains the quadratic baseline.

[P2 native index construction](sort/README.md) can generate the indexed input for P1 from the P0 input contract.
