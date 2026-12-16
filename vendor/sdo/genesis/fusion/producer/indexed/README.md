# NiCE-Fusion P1 — indexed name resolution

Experimental Linux x86-64 native host, 1050-byte ELF, no heap or hosted runtime. P0 remains the independent quadratic baseline. P1 accepts the same module directory, named symbols, relocations and payload as P0, with a new signature and a sorted index.

## NIRONP2 input contract

- Signature: eight bytes `NIRONP2\0`.
- Header, directory, named symbol records and named relocation records: exactly as [P0](../README.md).
- Immediately after the last named relocation: S little-endian u64 symbol IDs, sorted by the referenced 32-byte names in strictly increasing unsigned-byte lexicographic order.
- Payload follows the index. Module-order IDs and NIRONM1 output remain identical to P0. No index bytes enter runtime output.
- The input is immutable and seekable; output is distinct. Keep it staged and discard on any failure. Status codes and downstream validation are unchanged.

Each ID must be in [0,S), and every referenced name must have valid encoding. Strictly increasing names imply distinct IDs and names. Since S rows with distinct IDs cover a set of size S, every symbol is visited exactly once. No in-memory membership bitset is required. Binary search resolves relocations; missing names fail. All table extents are checked before traversal. Validation and emission together perform O(S + R log(1+S)) name operations; copying the directory and payload is additional linear work. Index construction is NOT included in this bound: the upstream compiler or separate tool must construct the sorted index. P1 does not sort names itself.

4352-byte explicit frame, at most 24 bytes nested return-address scratch (not total RSS or initial kernel stack). SHA-256 `b2eb82fa0a7afdd7f76876c2826f8855a65c0bd915b2b124b013b1ecf6c76b0c`. Index overhead is 8*S bytes in the build input only.

## Local measurements

Three-run medians on the same host, already prepared seekable files, same output, startup and file I/O included, no index construction or downstream linking included:

| S = R | P0 ms | P1 ms |
|---:|---:|---:|
| 100 | 6.357 | 1.093 |
| 300 | 51.097 | 3.974 |
| 1000 | 590.433 | 10.378 |
| 2000 | 2045.241 | 21.247 |

One environment/workload, not a universal speed claim. Disk seeks/cache behaviour and upstream index construction matter. 10,000 symbols and 10,000 relocations were tested with native L1/L0.

## Reproduction and tests

Canonical NAS0 and HEX; readable GNU assembly is an independent audit. Use G0 materialization or Unified NAS mode 0, as with P0. Run `python3 tests/test_fusion_producer_indexed.py` on Linux x86-64. Python is only an independent test oracle here, not the native production index builder. [P2](../sort/README.md) provides bounded native index construction. The Crystal emitter is still pending.
