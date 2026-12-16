# Niron Computational Bounds (NCB)

Research framework, not a claim of a new physical law or absolute
minimum assembler size. Hard constraints precede optimization.
Fix the required operation set R, observable semantics (including error
precedence and exact output), ISA, ABI, executable format, trust boundary,
feature baseline and workspace budget. Coverage Q=1 requires all R;
never trade correctness or coverage for bytes. For feasible programs p,
minimize the vector (S image bytes, M peak live workspace bytes, T time,
E energy). Retain nondominated profiles. Time/energy are hardware and
workload dependent. Energy must be measured, not inferred from code size.

## 1. Discrete lower bounds

For an independently decodable fixed-width symbol over N alternatives,
2^w >= N, hence w >= ceil(log2 N) = bit_length(N-1), including w=0
for N=1. Proof: injectivity and pigeonhole principle. A dense enumeration
attains that bound. The Shannon entropy H=-sum p_i log2 p_i bounds
expected prefix-code length, not native executable size. Correlated
records or external context can change the applicable alphabet.

NAS1->NAS0 internal alphabet: 256 raw byte alternatives, 256 label IDs
for each of 20 marker classes (define, rel8, rel32, abs32, B, BL, 14
conditional ARM branches). Thus 5376 alternatives, 13 fixed bits
necessary and sufficient per independent record. F1 uses 16 bits for
cheap aligned loads: (marker<<8)|payload, marker=0 for raw. A dense
13-bit index (class<<8)|payload has 3 bits less per record, but requires
packing/unpacking, dense marker conversion, and tail bounds.
For r raw records and s markers, virtual old NAS0 text length
V=3r+4s<=65536. Physical F1 length B=2(r+s)<=43690. A 13-bit stream would
occupy ceil(13(r+s)/8)<=35499. For raw-only data, an untagged byte array
is optimal at 8 bits per byte. Variable-length alternatives (escape,
bitset or separate payload and sparse fixups) need their own overhead
and worst-case accounting. This does not imply a 13-bit assembler.
Quantization here is exact discrete representation, not approximate
numeric quantization or quantum hardware.

Template compression: a fixed sequence of n native bytes stored as
two ASCII hex characters plus one space uses 3n bytes. Binary uses n.
F1 has 44 template bytes; 132->44 saves 88 table bytes, before decoder
code overhead. Mnemonic keys remain textual. In separate mode the old
canonical text is reconstructed. No statistical assumption is required.

## 2. Causal buffer reuse and prefix sums

A stage produces a bounded output disjoint from its live input.
At completion, the old input dies. Let buffers A,B have sufficient
capacity and let stage state be (input,output,length). The transition
(A,B,n)->(B,A,m) is valid after completion with no escaped alias.
Induction establishes equality with copying B back into A, because
the next stage reads only the new input's initialized prefix. The
removed copies avoid logically reading and writing 2 sum_i m_i bytes
(copy traffic, not necessarily DRAM traffic). F1 applies this rule
for all three transitions. This is a local sequential instance of
causal reuse; no global tick needed.

For instruction lengths l_i, P_j=sum_{i<j} l_i is its boundary offset.
Fixed-width x64 relative field p of width w: d=P_j-p-w. ARM branches:
d=(P_j-p)/4, endpoints aligned and immediate range checked.
Two passes over typed records retain original first-pass checks and
second-pass reference checks. Direct forward fixup lists are possible,
but must retain error precedence and prove worst-case memory.
F1 retains the NAS3/NAS2 textual boundaries; full fusion is not done.

## 3. Physical and microarchitectural cost

Model dependency DAG G with measured instruction latency l(v),
critical path L=max_path sum l(v). An idealized lower-bound model
for a fixed machine instruction stream is
cycles >= max(L, N_uops/W_retire, max_port workload/port_capacity).
Port assignment must be feasible; latencies and throughput vary by
operand and microarchitecture. Cache misses, branch prediction,
front-end delivery and operating-system overhead can dominate.
A streaming model additionally bounds time by bytes/BW and by
external I/O latency when serial. Do not sum overlapping terms or
treat measured medians as mathematical lower bounds.
Benchmark workload, CPU, OS, compiler revision, process launch,
warm/cold cache, bytes and medians separately. Measure energy with
supported counters or external instrumentation; no energy measurements
are claimed for current CI.

Legacy AH/BH/CH/DH can encode two logical byte states in one register,
but alias AX/EAX/RAX and cannot appear with a REX prefix in the same
instruction. EAX writes zero the high 32 bits; AL/AH writes do not.
Check overlapping live bits, flags, ABI and partial-register
dependencies before selecting shorter forms. Example MOV AH,imm8 is
2 bytes, MOV R8B,imm8 is 3; not substitutable without register
allocation and equivalence proof. Upper lanes of SIMD registers also
require explicit liveness and ISA semantics. AVX2/AVX-512 need CPUID
and OS extended-state support, no implicit baseline upgrade.

Published uops.info data for PDEP r64,r64,r64, measured reciprocal
throughput cycles: Zen2 19, Zen3 1, Zen4 1, Zen5 0.33, Arrow Lake-P 1.
This motivates profile-specific selection of bitfield operations rather
than assuming an instruction is always fast. SSE2 baseline remains.
AVX2/AVX-512, BMI2 profiles and high-byte allocation are research
candidates, not implemented F1 optimizations.

Landauer: ideal erasure of one unknown unbiased classical bit in
thermal equilibrium costs at least k_B*T*ln(2) (about 2.87e-21 J at
300 K). Margolus-Levitin: for appropriate isolated unitary quantum
evolution, orthogonalization time >= pi*hbar/(2*(E-E_ground)).
These bounds have different assumptions and units. Do not turn either
into an ELF byte count, clock cycle, CPU energy estimate, or justification
for reversibility of external effects. They motivate studying information
loss and data movement, not a direct quantum compiler speedup.

## 4. Search and proof

Kolmogorov complexity is uncomputable in general; no universal
formula returns the shortest equivalent arbitrary program. For a finite
candidate set and finite observation domain, exhaustive search yields
a minimum *within those bounds* if equivalence is decidable for that
domain. For machine snippets fix instruction set, initial states, live
register bits/flags, memory, effects, and execution bound; enumerate by
byte length, reject illegal encoding, prove equivalence (bitvectors or
exhaustive small domain), retain Pareto-optimal candidates. A bounded
timeout/unknown is not a proof. For an entire assembler, tests alone
cannot certify global optimality. Use structural lower bounds and
constructive upper bounds. The measured 3536-byte Unified is an upper
bound for its contract, not a lower bound. F1 is 3659 bytes; it changes
intermediate work, not the required public operation set.

Prior art: Shannon (1948), https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf ;
Vitanyi, https://arxiv.org/abs/2002.07674 ; Landauer generalization,
https://pmc.ncbi.nlm.nih.gov/articles/PMC9689189/ ; quantum speed bounds,
https://arxiv.org/abs/0905.3417 ; Intel ISA and optimization manuals,
https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html ;
https://uops.info/html-instr/PDEP_R64_R64_R64.html ;
STOKE (bounded/stochastic superoptimization),
https://arxiv.org/abs/1211.0557 . These are research references, not
production dependencies. No claim of novelty of standard theorems.

## Experimental NiCE validation

See [NiCE](NICE.md) for measured native profiles, fixed-width and contextual bounds, actual workspace versus encoded payload, and the selection decision. F1-C is smaller and faster on measured raw/mixed inputs; 13-bit and escape representations remain experimental. No absolute optimum is established.
