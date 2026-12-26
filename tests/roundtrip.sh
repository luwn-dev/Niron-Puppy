#!/bin/sh
# Apache-2.0. Compile Core with the final GCC and static musl, then verify
# that this independent build emits the native bootstrap's exact images.
set -eu
d=$(cd "$1" && pwd -P)
cd "$(dirname "$0")/.."
n=$d/tinycc/native
out=$d/roundtrip
mkdir "$out"
"$d/musl/static-cc" -std=iso9899:1990 -O2 -ffreestanding "$n/core.c" \
    puppy/runtime/sys_linux_x86_64.S -o "$out/core"
"$d/toolchain/bin/readelf" -l "$out/core" > "$out/headers.txt"
if grep -Eq 'INTERP|DYNAMIC' "$out/headers.txt"; then exit 1; fi
"$out/core" -o "$out/core-d" "$n/processed.c"
cmp "$out/core-d" "$n/core-d"
"$out/core" -o "$out/pp" bridge/pp.c
cmp "$out/pp" "$n/pp"
for name in emit image; do
    "$out/core" -o "$out/$name" "bridge/tinycc/$name.c"
    cmp "$out/$name" "$d/tinycc/$name"
done
"$out/image" < "$d/tinycc/tinycc.s" > "$out/tcc-a"
cmp "$out/tcc-a" "$d/tinycc/tcc-a"
echo 'Static GCC-built Puppy Core reproduced Core D, pp, emit, image and TinyCC A'
