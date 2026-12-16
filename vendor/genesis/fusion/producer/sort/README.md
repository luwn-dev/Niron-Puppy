# NiCE-Fusion P2 — native sorted-index construction

Linux x86-64 native host, 1295-byte ELF. P2 transforms [NIRONP1](../README.md) to [NIRONP2](../indexed/README.md) by constructing the sorted symbol-ID permutation in place in the output file. Existing P0, P1, L1 and L0 contracts are unchanged.

## File contract

Input (fd 0): immutable seekable named bundle. Output (fd 1): a new, empty, distinct regular file opened read/write (O_RDWR), without O_APPEND. No pipes or pre-existing nonempty output. Do not truncate an input or existing artifact to prepare output. Do not mutate either file during execution. P2 checks table extents, signed file-offset limits, symbol name encoding and uniqueness, and output descriptor mode/size. P1 validates references and relocation kinds; L1/L0 validate module placement and fixups. P2 does not certify the payload or enforce the final machine-image budget itself.

Using a fresh temporary directory, after G0 materialization of P2/P1/L1/L0:

```sh
work=$(mktemp -d)
./nice-sort < named.bin 1<>"$work/indexed.bin" &&
./nice-indexed < "$work/indexed.bin" > "$work/modules.bin" &&
./nice-layout < "$work/modules.bin" > "$work/l0.bin" &&
./nice-link < "$work/l0.bin" > "$work/image.bin"
```

Publish only after the whole chain succeeds; remove temporary files on failure. Status 0 success, 1 I/O, 2 invalid, 3 arithmetic/file-offset limit. Duplicate names may be detected after partial output. Do not consume a failed output.

## Memory and complexity

Initialize S original symbol IDs in the output, form an iterative max heap and extract the largest names into their final positions. The index is exactly 8*S bytes in the required NIRONP2 output. The original module order stays unchanged. After sorting, adjacent names must be strictly increasing. Names are read on demand from the original symbol table, and pairs of IDs are swapped in the output with pread/pwrite. No separate temporary index file, recursion or heap; explicit stack frame 4352 bytes plus at most 32 bytes return-address scratch. Kernel page cache and OS resources are not part of that count. Output disk space is input length + 8*S, subject to file limits and available storage; no separate disk budget field. P2 uses O(S log(1+S)) comparisons and O(1) explicit working memory. Full P2+P1 name resolution uses O(S log(1+S) + R log(1+S)) comparisons; copying bytes costs additional linear I/O.

SHA-256: `9236594677b5c04730fffb36d125ab3155dd986c3d1d876a0bbe3225f3aeb220`.

## Same-output local comparison

Three-run medians from one Linux x86-64 host, same shuffled named input files, S = R. P2+P1 includes index construction, both process startups, file I/O and indexed resolution; excludes L1/L0. Page cache is not controlled; this is not a full-compiler benchmark.

| S = R | P0 ms | P2 alone ms | P2+P1 ms |
|---:|---:|---:|---:|
| 100 | 6.466 | 3.464 | 4.708 |
| 300 | 50.307 | 7.517 | 10.194 |
| 1000 | 569.007 | 31.739 | 41.245 |
| 2000 | 2024.897 | 63.889 | 83.891 |

P0 remains the compact baseline and may be preferable for small bundles. Regression: 100 randomized cases, 10,000 symbols and relocations, name validation, output descriptor and write failure checks, canonical NAS0/HEX and independent assembly audit. Run `python3 tests/test_fusion_producer_sort.py`. Python and GNU assembler are independent test oracles; native index construction needs neither after materialization. Crystal verified emitter and binder remain pending.
