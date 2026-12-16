# NiCE-Fusion U0

Optional native Linux x86-64 NAS profile, 3913-byte ELF, same five
modes as Unified/F1-C/F2 and fixed frame 139328 bytes. No heap.
Canonical HEX and symbolic NAS0, independent assembly audit.

In full mode, NAS3 and NAS2 encode generated machine-byte groups
as one private tag (F8..FF for lengths 1..8) followed by the bytes.
The following stage consumes the tag rather than scanning generated
HEX text. NAS2 passes existing groups unchanged; NAS1 writes their
bytes directly into the sparse representation. User-supplied textual
tokens starting F8..FF are normalized to F7 only after the stage-3
text scanner: none can start a valid downstream instruction, named
label or HEX pair. Their length and failure precedence are preserved.
ASCII textual HEX remains supported. Public modes 0..3 retain their
textual interfaces. Private groups cannot be supplied directly.

For n native bytes, one group uses 1+n bytes instead of 3n bytes:
2 <= n+1 <= 3n for 1<=n<=8. A single register tracks the remaining
virtual output budget (65536 minus the original textual length);
all writes are preceded by checked budget subtraction. Thus the
physical output fits the original buffers. The final sparse stream
retains F2's proof. No enlarged buffer or changed public capacity.
This eliminates generated HEX expansion across both upper boundaries,
but not the remaining textual tokens, multiple passes or symbol table.

## Results

[Research CI](https://github.com/LuwnFM/Niron-Genesis/actions/runs/46386374287):
3659 differential scenarios, all five modes; all byte values in
generated groups, reserved-tag input collisions, limits and six real
canonical images; 35804 independent instruction/memory encodings.

Initial two-byte group header candidate: 4070 B. Cardinality-tagged
header and unified register budget: 3913 B (-157 B), +71 B over F2.
31 shuffled wall-clock medians in ms (startup and pipe I/O included):

| Workload | F2 | U0 |
|---|---:|---:|
| Raw HEX | .83098 | .83912 |
| RET | .77534 | .78539 |
| Mixed instructions | .36282 | .30320 |
| Named jumps | .69925 | .74674 |
| ARM relocations | .50556 | .54988 |
| Real Unified | .33917 | .33390 |
| Real F1-C | .34786 | .34691 |
| Real F2 | .34775 | .35531 |
| Real A2 encoder | .21482 | .22923 |
| Real A2 decoder | .20736 | .20524 |
| Real L0 | .20958 | .20128 |

Mixed workload time fell 16.4%; other inputs show mixed results.
No universal speed or executable-size benefit over existing NAS.
U0 is optional. Its reserved workspace is not smaller. Further
fusion must remove remaining token replay and share instruction
encoders before changing the default profile.
