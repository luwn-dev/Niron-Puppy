# Algebra of bounded assembler composition

Define F_i : bytes -> (status, bytes), i=0..3, with each stage's
existing grammar, capacity and output semantics. For successful results,
the next stage consumes exactly the previous output. For failure, the
composition stops at the first failed stage, and exposes no final bytes.
I/O errors at external boundaries are separate from pure input semantics.

The composition U = F0 o F1 o F2 o F3 is implementable with a fixed
workspace: two nonoverlapping 65536-byte buffers (input has an additional
sentinel byte and alignment padding), and the maximum live auxiliary
storage of any stage, not the sum of all stage frames. At each successful
transition, copy the exact bounded output to the input area and reset the
next stage's local state. Induction on the remaining stages proves the
composition law if every stage kernel and reset are equivalent. The
implementation's stage equivalence is tested, not claimed formally proven.

## Prefix sums and bit fields

For fixed instruction lengths l_i and label at instruction boundary j,
P_j = sum_{i<j} l_i. A rel32 fixup at field position p uses P_j-p-4;
rel8 uses P_j-p-1 with signed range validation. ARM branches use
(P_j-p)/4 with aligned endpoints, then mask and insert into the opcode.
The bounded 64 KiB image fits the supported ARM immediate ranges.
These formulas are the same in separate and unified NAS. Opcode
encoding uses bitfield insertion OR(base, field << shift) only where
fields are disjoint or the base bits are known zero.

## Implementation and next theorem obligations

Unified shares read/write loops, token scanner, register and immediate
parsers, hexadecimal emission, digits table, and fixed workspace.
The numeric pass retains its original distinct grammar. Sharing kernels
reduces text duplication and process starts while preserving original
error precedence and intermediate capacities.

A deeper binary fusion is possible when each token's expansion is a
homomorphism over concatenation, but token boundaries, comments,
symbol interning and intermediate capacity/error ordering require
separate proofs. In particular NAS0 accepts adjacent hex pairs while
NAS1 requires raw tokens of exactly two characters. Do not equate
their grammars. A direct typed token IR must preserve format-specific
semantics, account for virtual intermediate byte lengths, and keep
first-failing-stage precedence. A deferred error state per stage may
permit single-scan composition, but that is a design hypothesis, not
an implemented or proven result. Forward references still require
a second pass or bounded fixup records.

Prior art: Stage0's staged bootstrap
(https://github.com/oriansj/stage0-posix), NASM's multipass optimizer
(https://www.nasm.us/doc/nasm03.html), and pass fusion / shortcut
deforestation (https://cs.ioc.ee/tfp-icfp-gpce05/tfp-proc/18num.pdf).
No source copied from competitors. Composition/fusion itself is not
novel; specific implementation results are measured, not a record claim.
