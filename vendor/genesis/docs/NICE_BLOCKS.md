# NiCE: block, prefix and contextual coding

## Exact limits

For N=5376, log2(N)=12.3923174228. A single independent fixed-width
record needs 13 bits; a fixed block of k records needs ceil(log2(N^k)).
This follows by counting distinct ordered sequences and injectivity,
without a uniform-probability assumption. Five records require 62 bits
(12.4 per record), eight require 100 (12.5). Large blocks approach
log2(N) from above. Byte alignment, count and tail framing must be
included; block addressing is possible, but individual decoding costs
more than direct fixed-stride access.

Let t be a dense category rank 0..20 and v an 8-bit payload.
NiCE-B5 factors the Cartesian product: five payload bytes plus
C=sum(t_i*21^(4-i)), where 0<=C<21^5=4084101<2^22.
The 62-bit bound is achievable by this factorization. The measured
B5/64 uses a 64-bit byte-aligned block (12.8 bits/record for full blocks)
and zero-pads the final partial block, not a fully packed 62-bit stream.
Encoding uses Horner multiplication by 21; decoding repeated divmod 21
in reverse order. No wide division by 5376. Reciprocal-multiply and
vector alternatives are not implemented or benchmarked yet.

For independent uniform payload bytes and markers uniform conditional
on nonzero category probability p, H=8+h2(p)+p*log2(20). At p=.15,
H=9.2581295, at p=.30 H=10.1778693. Actual traces need measurement.
A simple prefix (flag 0 then 8 bits, or flag 1 then 5 rank bits and
8 payload bits) has expectation 9+5p bits, with final byte rounding
and record count outside the coded stream. A flag test alone does
not implement the bit cursor, boundary handling or length checks.

For equiprobable nonzero categories a complete prefix subtree uses
12 4-bit and 8 5-bit codewords (Kraft sum 1). With initial flag and
payload this is 9/13/14 bits and expectation 9+4.4p (9.66 at .15,
10.32 at .30). The finite prefix-set check is implemented; native
9/13/14 kernel is not. Entropy is an expected lower bound, not a
per-record fixed minimum; block or Huffman coding can approach it,
not only arithmetic/ANS coding. See
https://mathematical-tours.github.io/book/interactive/shannon-coding/
and https://morrison-lab.github.io/ids/source-coding.html .

NiCE-M8 uses a flag byte, up to 8 payload bytes, then one rank byte
per set bit; size n+ceil(n/8)+s for n records and s markers.
Full groups average 9+8p bits, smaller than dense16 when p<7/8
(up to tail rounding). For random access, a block directory or scan
is needed because block lengths vary. NiCE-P beats ideal B5/62 at
p<.68, and aligned B5/64 at p<.76, ignoring rounding. Known raw-only
context needs eight bits; the context must be carried or proven.
None of these formulas is a bound on complete native executable size.

## Native microbenchmark

Three optional kernels plus a dense16 copy reference are implemented
in research/nice-codecs. All use trusted dense ranks, not F1 ASCII
tags; conversion/validation excluded. Local AMD EPYC 9V74, Linux
x86-64, Python ctypes calls into native functions, 21 batches of 100
calls per median; 21845 records, fixed random seed, warmed buffers,
no process startup per call. Times are microseconds per whole buffer.
Not end-to-end NAS performance. 43008 value/rank/position inputs and
284 boundary/random cases passed locally, comparing independent
reference encodings and full native round-trip.

| Actual marker count | Dense16 B | P B | M8 B | B5/64 B |
|---:|---:|---:|---:|---:|
| 0 | 43690 | 24576 | 24576 | 34952 |
| 3280 | 43690 | 26626 | 27856 | 34952 |
| 6590 | 43690 | 28695 | 31166 | 34952 |
| 21845 | 43690 | 38229 | 46421 | 34952 |

| Marker count | Dense16 copy | P encode/decode | M8 encode/decode | B5 encode/decode |
|---:|---:|---:|---:|---:|
| 0 | 1.303 | 27.029 / 22.937 | 15.262 / 20.760 | 17.030 / 41.205 |
| 3280 | 1.350 | 28.669 / 28.010 | 18.846 / 22.174 | 16.889 / 41.620 |
| 6590 | 1.305 | 26.468 / 24.830 | 20.467 / 21.762 | 15.319 / 45.315 |
| 21845 | 1.347 | 34.110 / 27.859 | 14.970 / 18.871 | 15.623 / 39.153 |

The 17-byte plain copy is only a bandwidth baseline, not a complete
F1 parser or relocation pass. Native P encode/decode use 119+102 B,
M8 97+87 B, B5 95+85 B. These are isolated function sizes, not an
incremental ELF cost; integration may remove other code or need
additional validation. Dense16 remains preferable in the current
hot relocation path. P and M8 can reduce intermediate data but
cost more instructions. B5/64 has predictable block stride and
is smallest on the all-marker synthetic stream, but division makes
its decode slow. M8 can expand dense-marker streams.

No reserved NAS stack reduction, speedup over whole F1-C, external
wire format or universal Pareto optimality is established. Keep
F1-C unchanged. Evaluate actual category histograms, 9/13/14,
sparse five-bit ranks, constant-divisor lowering, bounds checking
and whole-pipeline measurements before selecting another format.
