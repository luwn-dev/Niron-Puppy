#!/bin/sh
# Puppy chain automation.
# Apache-2.0 (Niron-Puppy).
# Usage: sh scripts/puppy-chain.sh [build|test|single|chain|seed|selfhost|all]
set -eu
cd "$(dirname "$0")/.."
what=${1:-all}

say() {
  printf '[%s] %s\n' "$1" "$2"
}

stage_build() {
  say build "Puppy Core dev build"
  sh scripts/build-core-dev.sh
}

stage_test() {
  say test "dev tests (exit42, arith, negative)"
  sh tests/core/run.sh
}

stage_single() {
  say single "single translation unit profile"
  sh scripts/concat-core.sh
  cc -std=c99 -O0 -Wall -Wextra -o build/puppy-core-single build/puppy-core-single.c puppy/runtime/sys_linux_x86_64.S
  ./build/puppy-core-single -o build/exit42-single tests/core/exit42.c
  set +e
  ./build/exit42-single
  code=$?
  set -e
  if [ "$code" -ne 42 ]; then
    echo "FAIL single: exit $code (want 42)"
    return 1
  fi
  say single "single-TU compiler ok"
  cat > build/strtest.c <<'EOF'
typedef long i64;
i64 puppy_syscall(i64 n, i64 a, i64 b, i64 c);
int main(void) {
  puppy_syscall(1, 2, (i64)"HELLO", 5);
  return 0;
}
EOF
  ./build/puppy-core -o build/strtest build/strtest.c
  set +e
  ./build/strtest 2> build/strtest.err
  rc=$?
  set -e
  echo "strtest rc=$rc out=[$(cat build/strtest.err)]"
  cat > build/strtest2.c <<'EOF'
typedef struct S { int a; int b; } S;
S *mk(S *p) { return p; }
int main(void) {
  S s;
  S *p;
  s.a = 7;
  s.b = 8;
  p = &s;
  return mk(p)->a;
}
EOF
  ./build/puppy-core -o build/strtest2 build/strtest2.c
  set +e
  ./build/strtest2
  rc2=$?
  set -e
  echo "strtest2 rc=$rc2 (want 7)"
}

stage_chain() {
  say chain "Genesis smoke (G0 -> Unified NAS)"
  if ! command -v python3 >/dev/null 2>&1; then
    say chain "python3 not found, skipped"
    return 0
  fi
  mkdir -p build/chain
  python3 -c "from pathlib import Path; Path('build/chain/g0').write_bytes(bytes.fromhex(Path('vendor/genesis/genesis/seed/experimental/x86_64-linux.hex').read_text()))"
  chmod +x build/chain/g0
  ./build/chain/g0 < vendor/genesis/genesis/seed/experimental/x86_64-linux.hex > build/chain/g0.rebuilt
  cmp build/chain/g0 build/chain/g0.rebuilt
  say chain "G0 self-reproduction ok"
  ./build/chain/g0 < vendor/genesis/unified/x86_64-linux.hex > build/chain/nas
  chmod +x build/chain/nas
  ./build/chain/nas 0 < vendor/genesis/unified/x86_64-linux.nas0 > build/chain/nas.rebuilt
  cmp build/chain/nas build/chain/nas.rebuilt
  say chain "Unified NAS self-reproduction ok"
  ./build/chain/nas 0 < fixtures/entry.nas0 > build/chain/entry.bin
  say chain "entry fixture assembled ($(wc -c < build/chain/entry.bin) bytes)"
}

wrap_elf() {
  python3 - "$1" "$2" <<'PY'
import struct, sys
flat = open(sys.argv[1], 'rb').read()
out = sys.argv[2]
base = 0x400000
off = 0x100
stub = b'\xe8' + struct.pack('<i', 9) + b'\x89\xc7' + b'\xb8' + struct.pack('<I', 60) + b'\x0f\x05'
body = stub + flat
size = off + len(body)
hdr = bytearray(0x100)
hdr[0:4] = b'\x7fELF'
hdr[4] = 2
hdr[5] = 1
hdr[6] = 1
struct.pack_into('<H', hdr, 16, 2)
struct.pack_into('<H', hdr, 18, 0x3e)
struct.pack_into('<I', hdr, 20, 1)
struct.pack_into('<Q', hdr, 24, base + off)
struct.pack_into('<Q', hdr, 32, 64)
struct.pack_into('<I', hdr, 48, 0)
struct.pack_into('<H', hdr, 52, 64)
struct.pack_into('<H', hdr, 54, 56)
struct.pack_into('<H', hdr, 56, 1)
struct.pack_into('<I', hdr, 64, 1)
struct.pack_into('<I', hdr, 68, 5)
struct.pack_into('<Q', hdr, 72, 0)
struct.pack_into('<Q', hdr, 80, base)
struct.pack_into('<Q', hdr, 88, base)
struct.pack_into('<Q', hdr, 96, size)
struct.pack_into('<Q', hdr, 104, size)
struct.pack_into('<Q', hdr, 112, 0x1000)
open(out, 'wb').write(bytes(hdr) + b'\0' * (off - len(hdr)) + body)
PY
  chmod +x "$2"
}

stage_seed() {
  say seed "NAS3 pipeline smoke (Unified NAS mode a -> memory42)"
  [ -x build/chain/nas ] || stage_chain
  mkdir -p build/seed
  ./build/chain/nas a < vendor/genesis/examples/memory42-x64.nas3 > build/seed/memory42.flat
  echo "nas3 memory42 flat bytes=$(( $(wc -c < build/seed/memory42.flat) ))"
  od -An -tx1 -N 16 build/seed/memory42.flat
  wrap_elf build/seed/memory42.flat build/seed/memory42.elf
  set +e
  ./build/seed/memory42.elf
  rc=$?
  set -e
  echo "nas3 memory42 rc=$rc (want 42)"
  if [ "$rc" -ne 42 ]; then
    return 1
  fi
  say seed "NAS3 pipeline ok (Seed target assembler ready)"
  say seed "Seed first NAS3 source (seed/exit42.nas3)"
  ./build/chain/nas a < seed/exit42.nas3 > build/seed/seed-exit42.flat
  echo "seed exit42 flat bytes=$(( $(wc -c < build/seed/seed-exit42.flat) ))"
  wrap_elf build/seed/seed-exit42.flat build/seed/seed-exit42.elf
  set +e
  ./build/seed/seed-exit42.elf
  rc=$?
  set -e
  echo "seed exit42 rc=$rc (want 42)"
  if [ "$rc" -ne 42 ]; then
    return 1
  fi
  say seed "seed/exit42.nas3 ok"
  say seed "Seed NAS3 hello (write syscall)"
  ./build/chain/nas a < seed/hello.nas3 > build/seed/hello.flat
  echo "seed hello flat bytes=$(( $(wc -c < build/seed/hello.flat) ))"
  wrap_elf build/seed/hello.flat build/seed/hello.elf
  set +e
  out=$(./build/seed/hello.elf)
  rc=$?
  set -e
  echo "seed hello rc=$rc out=[$out] (want rc=0 out=[HI])"
  if [ "$rc" -ne 0 ] || [ "$out" != "HI" ]; then
    return 1
  fi
  say seed "seed/hello.nas3 ok"
  say seed "Seed NAS3 lexer (seed/lex.nas3 -> token dump)"
  ./build/chain/nas a < seed/lex.nas3 > build/seed/lex.flat
  echo "seed lex flat bytes=$(( $(wc -c < build/seed/lex.flat) ))"
  wrap_elf build/seed/lex.flat build/seed/lex.elf
  set +e
  ./build/seed/lex.elf < tests/core/exit42.c > build/seed/lex-exit42.out
  rc=$?
  ./build/seed/lex.elf < seed/tests/lex-sample.c > build/seed/lex-sample.out
  rc2=$?
  ./build/seed/lex.elf < seed/tests/lex-string.c > build/seed/lex-string.out
  rc3=$?
  set -e
  if [ "$rc" -ne 0 ] || [ "$rc2" -ne 0 ] || [ "$rc3" -ne 0 ]; then
    echo "FAIL seed lex: rc=$rc/$rc2/$rc3"
    return 1
  fi
  for pair in "exit42:build/seed/lex-exit42.out" "sample:build/seed/lex-sample.out" "string:build/seed/lex-string.out"; do
    name=${pair%%:*}
    file=${pair#*:}
    if ! cmp -s "$file" "seed/tests/lex-$name.expected"; then
      echo "FAIL seed lex: token dump differs for $name"
      echo "--- got ---"
      head -c 400 "$file" || true
      echo
      echo "--- want ---"
      head -c 400 "seed/tests/lex-$name.expected" || true
      echo
      return 1
    fi
    say seed "seed lex $name tokens ok ($(wc -l < "$file") tokens)"
  done
  say seed "Seed mini compiler (seed/cc.nas3 -> ELF64 on stdout)"
  ./build/chain/nas a < seed/cc.nas3 > build/seed/cc.flat
  echo "seed cc flat bytes=$(( $(wc -c < build/seed/cc.flat) ))"
  wrap_elf build/seed/cc.flat build/seed/cc.elf
  set +e
  ./build/seed/cc.elf < tests/core/exit42.c > build/seed/cc-exit42.elf 2>build/seed/cc-exit42.err
  rc=$?
  set -e
  if [ "$rc" -ne 0 ]; then
    echo "FAIL seed cc: rc=$rc compiling tests/core/exit42.c"
    cat build/seed/cc-exit42.err || true
    return 1
  fi
  echo "seed cc elf bytes=$(( $(wc -c < build/seed/cc-exit42.elf) ))"
  chmod +x build/seed/cc-exit42.elf
  set +e
  ./build/seed/cc-exit42.elf
  rc=$?
  set -e
  echo "seed cc exit42 rc=$rc (want 42)"
  if [ "$rc" -ne 42 ]; then
    return 1
  fi
  say seed "seed/cc.nas3 compiles exit42.c ok"
  cat > build/seed/cc-expr.c <<'EOF'
int main(void) { return (1 + 2) * 12 - 9; }
EOF
  ./build/seed/cc.elf < build/seed/cc-expr.c > build/seed/cc-expr.elf
  chmod +x build/seed/cc-expr.elf
  set +e
  ./build/seed/cc-expr.elf
  rc=$?
  set -e
  echo "seed cc expr rc=$rc (want 27)"
  if [ "$rc" -ne 27 ]; then
    return 1
  fi
  say seed "seed/cc.nas3 expression codegen ok"
}

show_error_context() {
  errfile=$1
  cat "$errfile"
  line=$(sed -n 's/.*puppy-core-single\.c:\([0-9][0-9]*\):.*/\1/p' "$errfile" | head -n1)
  if [ -n "$line" ]; then
    echo "--- puppy-core-single.c around $line ---"
    awk -v l="$line" 'NR>=l-4 && NR<=l+2 {printf "%d: %s\n", NR, $0}' build/puppy-core-single.c
  fi
}

stage_selfhost() {
  say selfhost "A -> B -> C fixpoint"
  [ -x build/puppy-core ] || stage_build
  [ -f build/puppy-core-single.c ] || sh scripts/concat-core.sh
  say selfhost "A compiles Core -> B"
  set +e
  ./build/puppy-core -o build/core-b build/puppy-core-single.c 2>build/selfhost-a.err
  rc=$?
  set -e
  if [ "$rc" -ne 0 ]; then
    show_error_context build/selfhost-a.err
    return 1
  fi
  say selfhost "B compiles Core -> C"
  set +e
  ./build/core-b -o build/core-c build/puppy-core-single.c 2>build/selfhost-b.err
  rc=$?
  set -e
  if [ "$rc" -ne 0 ]; then
    show_error_context build/selfhost-b.err
    say selfhost "core-b failed rc=$rc; probing with exit42"
    echo "--- core-b diagnostics ---"
    ls -l build/core-b build/puppy-core build/puppy-core-single.c || true
    file build/core-b || true
    command -v gdb || echo "no gdb"
    set +e
    ./build/core-b
    echo "core-b noargs rc=$?"
    od -An -tx1 -N 16 -j 256 build/core-b
    readelf -l build/core-b 2>/dev/null | head -n 30
    set -e
    echo "--- end diagnostics ---"
    set +e
    ./build/core-b -o build/exit42-b tests/core/exit42.c
    echo "core-b exit42 rc=$?"
    if command -v gdb >/dev/null 2>&1; then
      gdb -batch -ex run -ex "info registers rip rsp rax rdi rsi" -ex 'x/6i $rip' --args ./build/core-b -o build/exit42-c tests/core/exit42.c 2>&1 | tail -n 45
    fi
    set -e
    return 1
  fi
  if cmp -s build/core-b build/core-c; then
    say selfhost "B == C fixpoint, sha256 $(sha256sum < build/core-b | cut -d' ' -f1)"
  else
    say selfhost "B != C (not yet a fixpoint)"
    ls -l build/core-b build/core-c || true
    {
      echo "diff bytes: $(cmp -l build/core-b build/core-c 2>/dev/null | wc -l)"
      cmp -l build/core-b build/core-c 2>/dev/null | head -n 12 || true
      first=$(cmp -l build/core-b build/core-c 2>/dev/null | head -n1 | awk '{print $1}')
      echo "first diff offset=$first"
      if [ -n "$first" ]; then
        off=$((first - 1))
        st=$((off - 32))
        if [ "$st" -lt 0 ]; then st=0; fi
        echo "--- b bytes ---"
        od -An -tx1 -j "$st" -N 96 build/core-b
        echo "--- c bytes ---"
        od -An -tx1 -j "$st" -N 96 build/core-c
      fi
    } > ci-diff.log
    head -c 1000 ci-diff.log || true
    return 1
  fi
}

case "$what" in
  build) stage_build ;;
  test) stage_test ;;
  single) stage_single ;;
  chain) stage_chain ;;
  seed) stage_seed ;;
  selfhost) stage_selfhost ;;
  all)
    stage_build
    stage_test
    stage_single
    stage_chain
    stage_seed
    stage_selfhost
    # Compare independently produced compiler images on every complete run.
    root=$(mktemp -d build/native.XXXXXX)
    sh scripts/native-core.sh build/chain/g0 "$root/run"
    cmp build/core-c "$root/run/core-d"
    ${CC:-cc} -std=c90 -pedantic-errors -ffreestanding -fsyntax-only "$root/run/core.c" bridge/pp.c
    say native "host and G0 paths agree; freestanding C90 source check passed"
    ;;
  *)
    echo "usage: $0 [build|test|single|chain|seed|selfhost|all]"
    exit 2
    ;;
esac
say done "$what"
