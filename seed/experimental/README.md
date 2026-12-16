# G0 x64 experimental 242-byte candidate — 2026-12-16

The canonical seed remains 250 B; this is a separately reviewed candidate,
not yet a release or new trust root. Same standard non-overlapping ELF64
headers (120 B), code 122 B instead of 130 B, no undefined initial register
assumptions, no new ISA dependency. SHA-256:
`2f2484bde71ca3177871113c52011bd04924498a743ab60eb006954e08dcf7b1`.

The LF path reuses the already present comment-state reset at entry, EOF
reuses the zero stdin fd set before the successful read, and successful
EOF falls through the exit path by branching over the invalid status
setter. No change to strict grammar, dangling nibble validation, EINTR
retry, short write rejection, partial-output contract or fixed stack
reservation (8 persistent + 8 transient bytes). Linux syscall clobbers
and return value contract remain the same. No attempt to erase I/O checks,
rely on unspecified loader state or overlap ELF headers.

Reproduce: `python3 tests/test_seed_compact_candidate.py` compares the
canonical and experimental images against an independent grammar oracle,
1,280 contextual byte cases, 1,000 randomized inputs, long comments,
all current platform images, /dev/full, EOF and exact self reproduction.
GNU as/objcopy independently reproduce the image; neither is needed for
seed use. Candidate is not in the release allowlist or pinned Bootstrap.

Local x86-64 AMD EPYC 9V74, five-run medians (ms), dense lowercase random
HEX, subprocess startup and pipe I/O included, byte output checked.
Reproduce with `python3 tests/benchmark_seed_compact_candidate.py`.

| Image | Bytes | 16 KiB | 256 KiB | 1 MiB |
|---|---:|---:|---:|---:|
| Canonical G0 | 250 | 12.693 | 162.213 | 645.438 |
| Experimental | 242 | 11.911 | 166.588 | 623.556 |
| Fast | 319 | 1.131 | 5.025 | 17.655 |
| SIMD | 628 | 0.424 | 1.131 | 3.955 |

The 8 B (3.2%) file reduction is real; no consistent speedup is established.
At 256 KiB the candidate loses in this run. Keep Fast for substantial
materialization (buffered I/O), optionally SIMD for dense workloads.
Other measurements show SIMD can lose on formatted text, so do not make
it a universal default. Minimization is a Pareto problem, not an absolute
proof of smallest possible decoder.

AArch64 canonical 376 B = 120 B ELF + 256 B (64 fixed-width instructions).
The ARM experimental source reuses the comment-reset path, replaces
sentinel comparisons with bit tests, and removes redundant branches,
without changing the original read/write argument setup. Native
[ARM CI](https://github.com/luwn-dev/Niron-Genesis/actions/runs/49730552886)
independently assembled and verified 344 B (32 B smaller, 8.51%), exact
grammar, all platform images, invalid input, /dev/full and self reproduction.
The candidate HEX is the exact image from that successful native run:
`59be77c1bde771326f148e21ffa312db393dbb77e6f55c85c96d0a6776b827ea`.
A subsequent native test compares against that image and measures matched
current/candidate dense-input timings. No speed claim yet. Windows x64 canonical 1536 B:
three 512 B aligned file regions (headers, RX code, RW imports); shrinking
code alone will not shrink the image with this layout. Do not combine them
into unsafe RWX or use hard-coded Windows syscall numbers. PE loader,
alignment, imports and Windows 10 native compatibility must be validated.
