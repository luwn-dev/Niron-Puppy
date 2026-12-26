#!/bin/sh
# Apache-2.0. Optional diagnostic. Returns 1 on a mixed ABI mismatch.
# Run after the GCC tests. Keep core dumps disabled for the known failure.
set -eu
ulimit -c 0
d=$(cd "$1" && pwd)
t=$(cd "$2" && pwd)
cc="$d/gcc"
work="$d/tests/mixed"
mkdir -p "$work"
cd "$work"
for part in caller callee; do
    sed 's/long y;/double y;/' "../$part.c" > "$part.c"
    "$cc" -O2 -c "$part.c" -o "$part-gcc.o"
    "$t/tcc" -c "$part.c" -o "$part-tcc.o"
done
fail=0
for caller in gcc tcc; do
    for callee in gcc tcc; do
        "$cc" -Wl,-z,noexecstack "caller-$caller.o" "callee-$callee.o" \
            "$t/d/libtcc1.a" -o probe
        status=0
        ./probe || status=$?
        printf '%s caller / %s callee returned %d (expected 42)\n' "$caller" "$callee" "$status"
        if [ "$status" != 42 ]; then fail=1; fi
    done
done
exit "$fail"
