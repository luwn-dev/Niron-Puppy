# Small strict G0 and compact stage images

Puppy now selects the **242-byte** strict seed in pinned Genesis. Genesis
itself still designates the 250-byte file as canonical. No snapshot edits.
Compare [audit and measurements](PROFILES.md).

## G0 on Linux x86-64

One RX segment, 64-byte ELF header plus a 56-byte program header,
entry at offset 120. Preserve mixed-case hex, spaces and 09 through 0d,
comments from # through LF, split pairs across whitespace and comments,
the valid prefix before an error, EINTR retries and statuses 0/1/2.
With this layout a 236-byte goal allows 116 bytes of code. The Puppy
[trial](../bootstrap/g0.S) uses **100**, so 236 cannot be a lower bound.

| Offset range, end excluded | Work | Bytes |
|---|---|---:|
| 0..120 | ELF and program headers | 120 |
| 120..127 | Set byte slot, transfer length and empty nibble | 7 |
| 127..129 | Clear comment state | 2 |
| 129..159 | Select read, shared syscall, retry, EOF and exits | 30 |
| 159..204 | Distinguish read/write success and classify input | 45 |
| 204..220 | Save or pair digit and request write | 16 |

Read and write use file descriptors equal to their Linux syscall numbers.
A result of one succeeds, -4 retries. The unsigned comparison against one
rejects other negative errors. Zero means EOF on read or I/O error on
write. BL is ff whenever a write starts, and EDI still holds 1.
A pending nibble on EOF gives 2. A byte at RSP-8 stays available within
the AMD64 SysV red zone until the exit sequence. There are no calls.
The comment flag is set conditionally. After exchanging AL and BL,
shifting AL by four moves old bit 4 to carry. Only the empty sentinel
has that bit set. No arithmetic depends on uninitialized register bits.

There are at least 34 distinguishable live grammar states. A high nibble
is absent or one of sixteen values, independently inside or outside a
comment. EOF distinguishes pending from empty. LF followed by a low digit
exposes a saved value. A non-hex G distinguishes comment status by the
immediate error versus continued consumption (append LF and the missing
digit if needed). This requires at least six bits of logical state. It
does not imply a machine-code lower bound. **220 is a constructive upper
bound** on the minimum for this layout. A global minimum remains unknown.
Review on another native host before proposing the trial upstream.

## Larger savings later

Run `python3 tests/padding.py build/native` on trusted outputs of
native-core.sh. The experiment changes file extents, preserves memory
sizes and addresses, and aligns the second file-backed segment to a page.
Each shorter program independently rebuilt its original successor exactly.

| Tool | Original file | Trial file | Reproduced |
|---|---:|---:|---|
| Rung | 4096 | 1943 | Pilot |
| Pilot | 1048576 | 22644 | Core A |
| Core A | 2097152 | 88878 | Core B |

The experiment removes 3,036,359 file bytes on these inputs. It does
not measure resident memory. Later, generate correct extents inside
Rung and Pilot and remove the padding step in the driver. Keep Python
outside the bootstrap. Test empty data, segment boundaries and large
inputs on each platform first.

## NAS

Use Unified as the single text assembler. Test the F1-C short-token
path and U0 byte groups inside it, one change at a time. Compare all
five modes, invalid inputs, precedence and real Rung timings before
promoting anything. No extra NAS4 or buffered G0 needed. For a future
binary emitter, measure U1 with its producer, names and layout included.
Keep the P2 → P1 → L1 → L0 module example independent of the C path.
