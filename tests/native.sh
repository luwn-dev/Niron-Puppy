#!/bin/sh
# Apache-2.0. Linux x86-64 bootstrap regression tests, no host C toolchain.
set -eu
cd "$(dirname "$0")/.."
d=$1
case "$d" in /*) ;; *) d=$PWD/$d;; esac
t=$d/checks
mkdir "$t"
expect() {
  want=$1
  shift
  rc=0
  "$@" 2>"$t/last.stderr" || rc=$?
  if [ "$rc" != "$want" ]; then
    cat "$t/last.stderr" >&2
    echo "$*: got $rc, expected $want" >&2
    exit 1
  fi
}
for stage in core-a core-b core-c core-d; do
  for feature in updates flow byteargs; do
    "$d/$stage" -o "$t/$stage-$feature" "tests/core/$feature.c"
    expect 42 "$t/$stage-$feature"
  done
done
# C99-lite: declaration in a for initializer, shadowing ends at loop exit.
echo 'int main(void){int i=42;for(int i=0;i<2;i++){}return i;}' > "$t/scope.c"
"$d/core-d" -o "$t/scope" "$t/scope.c"
expect 42 "$t/scope"
for body in 'goto missing;' 'x: x: return 0;' 'case 4: return 1;' \
  'switch(1){case 2: break; case 2: break;}' 'switch(0){continue;}' \
  'switch(1){default: break; default: break;}' 'int *p; p *= 4;' \
  'int a[4]; a++;' 'for(int j=0;j<2;j++){} return j;'
do
  echo "int main(void){ $body }" > "$t/invalid.c"
  expect 2 "$d/core-d" -o "$t/invalid" "$t/invalid.c" 2>"$t/error"
  [ ! -e "$t/invalid" ]
done
cat > "$t/constants.h" <<'HEADER'
#ifndef CONSTANTS
#define CONSTANTS
#define ADD(a, b) ((a) + (b))
#define SIX() 6
#define TWICE(x) ADD(x,x)
#endif
HEADER
cat > "$t/main.c" <<'SOURCE'
#include "constants.h"
#include "constants.h"
#define YES 1
#undef YES
#if defined(CONSTANTS) && !defined YES && (0 || 1)
int main(void) {
  char *s = "TWICE(2)";
  if (s[0] != 'T') return 1;
  return ADD(TWICE(TWICE(9)), /*no replacement here*/ SIX());
}
#else
#error wrong_branch
#endif
SOURCE
"$d/pp" "$t/main.c" > "$t/expanded.c"
"$d/core-d" -o "$t/macro" "$t/expanded.c"
expect 42 "$t/macro"
cat > "$t/paste.c" <<'SOURCE'
#include <constants.h>
#define SUFFIX(x) val ## x
#define TEXT(x) #x
#define APPLY(x) A ## x
#define PTR_SIZE 8
#if PTR_SIZE == 4
#error wrong_branch
#elif defined(CONSTANTS) && PTR_SIZE == 8
int main(void) {
  int val7 = 35;
  char *s = TEXT(test);
  if (s[1] != 'e') return 1;
  return APPLY(DD)(SUFFIX(7),
                   7);
}
#else
#error wrong_branch
#endif
SOURCE
"$d/pp" -I "$t" "$t/paste.c" > "$t/paste-expanded.c"
"$d/core-d" -o "$t/paste" "$t/paste-expanded.c"
expect 42 "$t/paste"
for input in '#if 1' '#endif' '#define F(x,x) x' '#if 1 + 1' '/*' '#unknown'; do
  echo "$input" > "$t/bad.c"
  expect 2 "$d/pp" "$t/bad.c" > "$t/out"
  [ ! -s "$t/out" ]
done
printf '#define F(x) x\nF(a,b)\n' > "$t/bad.c"
expect 2 "$d/pp" "$t/bad.c" > "$t/out"
expect 1 "$d/pp" "$t/nonexistent" > "$t/out"
echo '#include "loop.h"' > "$t/loop.h"
expect 3 "$d/pp" "$t/loop.h" > "$t/out"
echo 'unknownword' > "$t/bad.rung"
expect 2 "$d/rung" < "$t/bad.rung" > "$t/out"
[ ! -s "$t/out" ]
dd if=/dev/zero of="$t/large" bs=1048576 count=1 2>/dev/null
for stage in rung pilot; do
  expect 3 "$d/$stage" < "$t/large" > "$t/out"
  [ ! -s "$t/out" ]
done
if [ -c /dev/full ]; then
  expect 1 "$d/rung" < bootstrap/pilot.rung > /dev/full
  expect 1 "$d/pilot" < tests/core/exit42.c > /dev/full
  expect 1 "$d/pp" "$t/main.c" > /dev/full
fi
echo 'Native control flow, update, scope, preprocessing, error and limit checks passed'
