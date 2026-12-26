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
echo 'TinyCC: native samples, malformed input, libc, tcctest, 22 ABI and 3 VLA cases passed'
