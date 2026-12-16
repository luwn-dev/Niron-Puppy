# NiCE block and prefix kernels

Experimental native SysV x86-64 functions, not standalone assemblers.
All seven functions occupy 602 flat machine bytes; SHA-256
701bee4376a81f1dc8ce7eca88c03060d2f8cdcb9e96251e78e05e38dc769f22.
The .S is independently audited against the canonical .hex. The shared
object used by the Python test harness is not a production dependency.

| Kernel | Encode bytes | Decode bytes |
|---|---:|---:|
| NiCE-P (9/14) | 119 | 102 |
| NiCE-M8 | 97 | 87 |
| NiCE-B5/64 | 95 | 85 |

Plain 16-bit copy is 17 B. Mask encoder saves/restores RBX (8 B stack);
other kernels have no explicit stack except the call ABI return address.
No heap or external calls.

**Trusted internal ABI only:** rdi input, rsi output, rdx record count.
Records are two bytes, payload then a dense rank 0..20; not F1 ASCII tags.
Buffers must be distinct, live, nonoverlapping and sufficiently large,
count/length/address arithmetic validated by the caller. Encoder returns
written bytes, decoder returns consumed bytes. Decoders accept only
streams produced by the corresponding encoder, known record count and
three accessible zero guard bytes after encoded data (prefix decoder
uses a dword load). Decoder output capacity >= 2*n. Encoder capacities:
P ceil(14*n/8); M8 2*n+ceil(n/8); B5 8*ceil(n/5).
No arbitrary external input validation, authentication or truncation
detection; no integration into F1-C, no stack budget reduction in NAS.
For distribution, a separate checked length/tag/tail parser is required.
Do not expose these kernels as a safe untrusted wire decoder.

Run `python tests/test_nice_codecs.py` on Linux x86-64 for byte comparison,
boundary and native round-trip tests plus local benchmark.
See [block and entropy model](../../docs/NICE_BLOCKS.md).
