#!/bin/sh
# Apache-2.0. Linux amd64. Only the supplied G0 may be prebuilt.
set -eu
[ "$#" = 2 ] || { echo "usage: sh scripts/native-core.sh /path/to/g0 NEW_DIRECTORY" >&2; exit 2; }
g0=$1
case "$g0" in /*) ;; *) g0=$PWD/$g0;; esac
d=$2
case "$d" in /*) ;; *) d=$PWD/$d;; esac
cd "$(dirname "$0")/.."
umask 077
mkdir "$d"
gen=vendor/genesis
seed=$gen/genesis/seed
nashex=$gen/unified/x86_64-linux.hex
# Default materialization is the strict 242-byte candidate in pinned Genesis.
# Accept the previous strict pin for existing callers. Always compare bytes.
case ${PUPPY_G0_PROFILE:-auto} in
  auto)
    case $(wc -c < "$g0") in
      250) self=$seed/x86_64-linux.hex ;;
      242) self=$seed/experimental/x86_64-linux.hex ;;
      *) echo "Expected a 242 or 250 byte G0" >&2; exit 2 ;;
    esac ;;
  canonical) self=$seed/x86_64-linux.hex ;;
  compact) self=$seed/experimental/x86_64-linux.hex ;;
  trial) self=bootstrap/g0.hex ;;
  *) echo 'Unknown or retired PUPPY_G0_PROFILE' >&2; exit 2 ;;
esac
"$g0" < "$self" > "$d/g0"
cmp "$g0" "$d/g0"
"$g0" < "$nashex" > "$d/nas"
chmod +x "$d/nas"
"$d/nas" 0 < "$gen/unified/x86_64-linux.nas0" > "$d/nas.check"
cmp "$d/nas" "$d/nas.check"
echo 'Verified G0 and Unified NAS'
"$d/nas" a < bootstrap/rung.nas3 > "$d/rung.flat"
[ "$(wc -c < "$d/rung.flat")" -le 4096 ]
dd if="$d/rung.flat" of="$d/rung" bs=4096 conv=sync 2>/dev/null
chmod +x "$d/rung"
"$d/rung" < bootstrap/pilot.rung > "$d/pilot"
chmod +x "$d/pilot"
echo 'Built Rung and Pilot'
# Keep comments and all C tokens. Only the already-included header is redundant.
for f in puppy/core/puppy.h puppy/core/arena.c puppy/core/buf.c puppy/core/diag.c \
         puppy/core/lex.c puppy/core/type.c puppy/core/compile.c puppy/core/elf.c \
         puppy/core/main.c puppy/runtime/mini.c
do
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      '#include "puppy.h"'|'#include "../core/puppy.h"') continue ;;
    esac
    printf '%s\n' "$line"
  done < "$f"
done > "$d/core.c"
"$d/pilot" < "$d/core.c" > "$d/core-a"
chmod +x "$d/core-a"
"$d/core-a" -o "$d/core-b" "$d/core.c"
"$d/core-b" -o "$d/core-c" "$d/core.c"
cmp "$d/core-b" "$d/core-c"
echo 'Core B and C identical'
for stage in pilot core-a core-b core-c; do
  for test in exit42 arith negative/bad; do
    src=tests/core/$test.c
    out=$d/$stage-${test##*/}
    rc=0
    if [ "$stage" = pilot ]; then
      "$d/pilot" < "$src" > "$out" 2>"$out.err" || rc=$?
    else
      "$d/$stage" -o "$out" "$src" 2>"$out.err" || rc=$?
    fi
    if [ "$test" = negative/bad ]; then
      [ "$rc" = 2 ] && [ ! -s "$out" ] || exit 1
    else
      [ "$rc" = 0 ] || exit 1
      chmod +x "$out"
      "$out" || rc=$?
      [ "$rc" = 42 ] || exit 1
    fi
  done
  echo "$stage passed exit42, arith and negative/bad"
done
# Rebuild the compiler using its own preprocessor, including header handling.
"$d/core-c" -o "$d/pp" bridge/pp.c
"$d/pp" bridge/pp.c > "$d/pp.c"
"$d/core-c" -o "$d/pp-again" "$d/pp.c"
cmp "$d/pp" "$d/pp-again"
"$d/pp" --core puppy/core/arena.c puppy/core/buf.c puppy/core/diag.c \
  puppy/core/lex.c puppy/core/type.c puppy/core/compile.c puppy/core/elf.c \
  puppy/core/main.c puppy/runtime/mini.c > "$d/processed.c"
"$d/core-c" -o "$d/core-d" "$d/processed.c"
cmp "$d/core-c" "$d/core-d"
echo 'Preprocessor reproduced; Core D identical after processing original sources'
/bin/sh tests/native.sh "$d"
