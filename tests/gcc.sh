#!/bin/sh
# Apache-2.0. Linux amd64. Verify the compiler and interoperability with TinyCC.
set -eu
cd "$(dirname "$0")/.."
d=$1
t=$2
out=$d/tests
mkdir -p "$out"
check42() {
    rc=0
    "$@" || rc=$?
    [ "$rc" = 42 ] || { echo "unexpected status $rc from $*" >&2; exit 1; }
}
for stage in a b c; do
    cc="$d/gcc-$stage"
    [ "$("$cc" -dumpmachine)" = x86_64-unknown-linux-gnu ]
    for opt in 0 2; do
        for test in arith byteargs flow updates; do
            "$cc" -std=iso9899:1990 -pedantic-errors -O"$opt" "tests/core/$test.c" -o "$out/$stage-$opt-$test"
            check42 "$out/$stage-$opt-$test"
        done
    done
    if "$cc" -c tests/core/negative/bad.c -o "$out/bad.o" 2>"$out/$stage.err"; then exit 1; fi
    [ ! -s "$out/bad.o" ]
done
cc=$d/gcc-c
cat > "$out/callee.c" <<'END'
#include <stdarg.h>
struct pair { long x; long y; };
long sum(struct pair p, int n, ...) {
    va_list ap;
    long s = p.x + (long)p.y;
    va_start(ap, n);
    while (n--) s += va_arg(ap, int);
    va_end(ap);
    return s;
}
END
cat > "$out/caller.c" <<'END'
struct pair { long x; long y; };
extern long sum(struct pair, int, ...);
int main(void) {
    struct pair p = { 10, 4 };
    return sum(p, 7, 1, 2, 3, 4, 5, 6, 7);
}
END
for part in caller callee; do
    "$cc" -O2 -c "$out/$part.c" -o "$out/$part-gcc.o"
    "$t/tcc" -c "$out/$part.c" -o "$out/$part-tcc.o"
done
"$cc" -Wl,-z,noexecstack "$out/caller-gcc.o" "$out/callee-tcc.o" "$t/d/libtcc1.a" -o "$out/forward"
"$cc" -Wl,-z,noexecstack "$out/caller-tcc.o" "$out/callee-gcc.o" -o "$out/reverse"
check42 "$out/forward"
check42 "$out/reverse"
echo "Verified GCC stages A/B/C, -O0/-O2, malformed C and mixed TinyCC/GCC calls"
