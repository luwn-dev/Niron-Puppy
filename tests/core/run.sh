#!/bin/sh
# Run the Puppy Core dev-profile tests. Each positive test must exit with 42;
# the negative test must fail with exit code 2 and leave no output file.
# Apache-2.0 (Niron-Puppy).
set -eu
cd "$(dirname "$0")/../.."
sh scripts/build-core-dev.sh
fail=0
for t in tests/core/*.c; do
  name=$(basename "$t" .c)
  ./build/puppy-core -o "build/$name" "$t"
  set +e
  "./build/$name"
  status=$?
  set -e
  if [ "$status" -ne 42 ]; then
    echo "FAIL $name: exit $status (want 42)"
    fail=1
  else
    echo "ok   $name"
  fi
done
set +e
./build/puppy-core -o build/neg-out tests/core/negative/bad.c
neg=$?
set -e
if [ "$neg" -ne 2 ]; then
  echo "FAIL negative/bad: exit $neg (want 2)"
  fail=1
elif [ -e build/neg-out ]; then
  echo "FAIL negative/bad: partial output file exists"
  fail=1
else
  echo "ok   negative/bad"
fi
exit $fail
