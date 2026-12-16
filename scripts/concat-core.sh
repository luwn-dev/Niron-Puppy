#!/bin/sh
# Concatenate Puppy Core into a single translation unit for the Seed profile.
# Apache-2.0 (Niron-Puppy). Strips the #include lines and the include guard-free
# header is prepended once; no preprocessor is required by the result.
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
  grep -v '^#include' "$f" >> "$out" || true
  printf '\n' >> "$out"
done
echo "wrote $out"
