#!/bin/sh
# Apache-2.0. Run inside the Puppy tree, using pinned upstream tests in $1/src.
set -eu
d=$1
src=$d/src
t=$d/tests
mkdir -p "$t/fixture"
tcc() { "$d/d/tcc" -B"$d/d" "$@"; }
expect42() {
    status=0
    "$@" || status=$?
    [ "$status" = 42 ] || { echo "$* returned $status" >&2; exit 1; }
}
# The translator buffers output until it has accepted the entire unit.
check_emit_status() {
    rc=0
    "$d/emit" 2>"$t/emit.log" || rc=$?
    [ "$rc" = "$1" ] || { echo "emit returned $rc, expected $1" >&2; exit 1; }
}
echo 'int x; __attribute__((packed)) int y;' > "$t/unsupported.c"
check_emit_status 2 < "$t/unsupported.c" > "$t/reject.s"
[ ! -s "$t/reject.s" ]
dd if=/dev/zero of="$t/large" bs=1048576 count=2 2>/dev/null
check_emit_status 3 < "$t/large" > "$t/reject.s"
[ ! -s "$t/reject.s" ]
if [ -c /dev/full ]; then
    echo 'int x;' > "$t/valid.c"
    check_emit_status 1 < "$t/valid.c" > /dev/full
fi
# Exercise the ELF writer independently with this assembly profile.
printf '%s\n' '.text' 'main:' 'mov eax,42' 'ret' > "$t/exit.s"
"$d/image" < "$t/exit.s" > "$t/exit"
chmod +x "$t/exit"
expect42 "$t/exit"
reject_image() {
    rc=0
    "$d/image" > "$t/reject.elf" 2> "$t/image.log" || rc=$?
    [ "$rc" = "$1" ] && [ ! -s "$t/reject.elf" ] || exit 1
}
printf 'main:\njmp .missing\n' | reject_image 2
printf 'main:\nmain:\n' | reject_image 2
printf 'main:\nunknown rax,rax\n' | reject_image 2
printf 'main:\n.zero 9999999\n' | reject_image 3
printf 'main:\n.byte 256\n' | reject_image 3
if [ -c /dev/full ]; then
    rc=0
    "$d/image" < "$t/exit.s" > /dev/full 2> "$t/image.log" || rc=$?
    [ "$rc" = 1 ]
fi
"$d/driver" -v > "$t/version" 2>&1
grep -q 'tcc version 0\.9\.27' "$t/version"
# Exercise separate compilation, static archive lookup and external calls.
echo 'int add(int a, int b) { return a + b; }' > "$t/add.c"
echo 'extern int add(int, int); int main(void) { return add(15, 27); }' > "$t/main.c"
tcc -c "$t/add.c" -o "$t/add.o"
"$d/driver" -ar rcs "$t/libadd.a" "$t/add.o"
tcc -c "$t/main.c" -o "$t/main.o"
"$d/driver" "$t/main.o" "$t/libadd.a" -o "$t/split"
expect42 "$t/split"
for name in arith flow updates byteargs; do
    expect42 tcc -run "tests/core/$name.c"
    tcc "tests/core/$name.c" -o "$t/$name"
    expect42 "$t/$name"
done
if tcc -c tests/core/negative/bad.c -o "$t/bad.o" 2>"$t/bad.log"; then
    echo 'Unexpectedly compiled malformed C' >&2
    exit 1
fi
[ ! -s "$t/bad.o" ]
printf '%s\n' '#include <stdio.h>' 'int main(void) { return puts("Puppy to TinyCC") < 0; }' > "$t/hello.c"
tcc "$t/hello.c" -o "$t/hello"
[ "$("$t/hello")" = 'Puppy to TinyCC' ]
tcc -run "$src/tests/vla_test.c" > "$t/vla.log"
# The upstream test enables additional coverage with this feature selector.
echo '#define GCC_MAJOR 12' > "$t/fixture/config.h"
tcc -I"$t/fixture" -I"$src" -o "$t/tcctest" "$src/tests/tcctest.c" -lm
PATH=/puppy-test "$t/tcctest" > "$t/tcctest.log"
PATH=/puppy-test tcc -I"$t/fixture" -I"$src" -lm -run "$src/tests/tcctest.c" > "$t/run.log"
cmp "$t/tcctest.log" "$t/run.log"
tcc -I"$src" -c "$src/tests/abitest.c" -o "$t/abi.o"
tcc -nostdinc -I"$src/include" -I"$d/headers" -c "$src/libtcc.c" -o "$t/libtcc.o"
tcc -o "$t/abi" "$t/abi.o" "$t/libtcc.o" -ldl -lm
"$t/abi" -B"$d/d" > "$t/abi.log" 2>&1
[ "$(grep -c 'success' "$t/abi.log")" = 22 ]
[ "$(grep -c 'success' "$t/vla.log")" = 3 ]
echo 'TinyCC: emitter errors, archive, native samples, malformed input, libc, tcctest, 22 ABI and 3 VLA cases passed'
