#!/bin/sh
# Development build of Puppy Core with the system C compiler.
# Apache-2.0 (Niron-Puppy). Dev profile only: the trusted bootstrap profile
# builds the same sources through Puppy Seed instead.
set -eu
cd "$(dirname "$0")/.."
cc=${CC:-cc}
mkdir -p build
$cc -std=c99 -O0 -g -Wall -Wextra -I puppy/core \
  -o build/puppy-core \
  puppy/core/arena.c puppy/core/buf.c puppy/core/diag.c puppy/core/lex.c \
  puppy/core/type.c puppy/core/compile.c puppy/core/elf.c puppy/core/main.c \
  puppy/runtime/mini.c puppy/runtime/sys_linux_x86_64.S
echo "built build/puppy-core"
