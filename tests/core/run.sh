#!/bin/sh
# Run the Puppy Core dev-profile tests. Each test program must exit with 42.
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
exit $fail
