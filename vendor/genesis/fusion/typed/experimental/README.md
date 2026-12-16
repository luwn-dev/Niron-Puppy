# U1 compact Windows PE candidate

The existing 5120 B image uses 4096 raw code bytes although the code's
virtual extent is only 982 B. Keeping the same 512 B PE file alignment
and 4096 B section alignment, reduce code raw bytes to 1024, move the
512 B import region from file offset 0x1200 to 0x600, preserve its RVA
0x2000 and update SizeOfCode / SizeOfRawData / PointerToRawData.
The 2048 B candidate is 60% smaller. The same RX .text and RW .idata,
entry point, image base, virtual size, imports, code, stack reserve,
ABI and mitigation flags remain. There is no merged RWX section or
reduced stack commitment. Source adjusts the file-to-RVA displacement
by +0xc00 on data label references; all loaded instruction and import
bytes are identical.

Build audit: `python3 fusion/typed/generate_windows.py --compact`
then GNU as/objcopy as in tests. Exact candidate SHA-256:
`f8cdb68e6035ec770cc45fa443739a3ef1bdd695cd8b287d8df725a560f75c56`.
The original is generated without the flag. Existing CI fixture builds
both, checks identical loaded code/import bytes and canonical hex, and
runs the same 121 native cases on Windows with both (including all
register pairs, malformed input, budget and 1 MiB stream).
No new speed claim; runtime behavior should be the same, file size is not
working memory. Windows native CI acceptance and Windows 10 testing
are still separate gates. The canonical image and release pin are unchanged.
