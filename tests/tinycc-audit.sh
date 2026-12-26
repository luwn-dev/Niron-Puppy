#!/bin/sh
# Apache-2.0. Optional independent audit only. Requires GCC, outside bootstrap.
set -eu
d=$(CDPATH= cd -- "$1" && pwd)
cd "$(dirname "$0")/.."
export LC_ALL=C
t=$d/audit
mkdir "$t"
gcc -std=c90 -O0 -ffreestanding -Wall -Wextra -pedantic-errors -o "$t/emit" \
    bridge/tinycc/emit.c puppy/runtime/sys_linux_x86_64.S
gcc -E -P -undef -nostdinc -I"$d/headers" "$d/src/tcc.c" > "$t/reference.i"
"$t/emit" < "$t/reference.i" > "$t/reference.s"
cmp "$t/reference.s" "$d/tinycc.s"
gcc -std=c90 -O0 -ffreestanding -Wall -Wextra -pedantic-errors -o "$t/image" \
    bridge/tinycc/image.c puppy/runtime/sys_linux_x86_64.S
"$t/image" < "$t/reference.s" > "$t/reference.elf"
cmp "$t/reference.elf" "$d/tcc-a"
# Use the same feature flags and source name for __FILE__ and __BASE_FILE__.
gcc -std=gnu99 -O0 -w -fpermissive -fno-omit-frame-pointer \
    -I"$d/tests/fixture" -I"$d/src" -o "$t/ref" "$d/src/tests/tcctest.c" -lm
PATH=/puppy-test "$t/ref" > "$t/reference.log"
cmp "$t/reference.log" "$d/tests/tcctest.log"
# The upstream ABI harness is also run from a system-compiled caller.
gcc -std=gnu99 -O0 -w -I"$d/src" -no-pie "$d/src/tests/abitest.c" \
    "$d/tests/libtcc.o" "$d/d/libtcc1.a" -ldl -lm -o "$t/abi"
"$t/abi" -B"$d/d" > "$t/abi.log" 2>&1
cmp "$t/abi.log" "$d/tests/abi.log"
echo "Matched generated assembly and ELF, tcctest output and host ABI harness"
