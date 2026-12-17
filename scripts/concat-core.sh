#!/bin/sh
# Concatenate Puppy Core into a single translation unit for the Seed profile.
# Apache-2.0 (Niron-Puppy). Strips #include lines, /* */ comments and empty
# lines: the Seed/NAS text pipeline has a 64 KiB (65536 B) intermediate buffer
# per stage, so the TU must stay under that limit. The sources stay readable.
set -eu
cd "$(dirname "$0")/.."
out=build/puppy-core-single.c
mkdir -p build
: > "$out"
for f in \
  puppy/core/puppy.h \
  puppy/core/arena.c \
  puppy/core/buf.c \
  puppy/core/diag.c \
  puppy/core/lex.c \
  puppy/core/type.c \
  puppy/core/compile.c \
  puppy/core/elf.c \
  puppy/core/main.c \
  puppy/runtime/mini.c; do
  grep -v '^#include' "$f" | awk '
{
  line = $0
  outl = ""
  while (1) {
    if (incom) {
      i = index(line, "*/")
      if (i == 0) { line = ""; break }
      line = substr(line, i + 2)
      incom = 0
    } else {
      i = index(line, "/*")
      if (i == 0) { outl = outl line; break }
      outl = outl substr(line, 1, i - 1)
      line = substr(line, i + 2)
      incom = 1
    }
  }
  if (outl != "") print outl
}' >> "$out" || true
  printf '\n' >> "$out"
done
echo "wrote $out ($(wc -c < "$out") bytes)"
