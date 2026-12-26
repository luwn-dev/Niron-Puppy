#!/bin/bash
# Apache-2.0. Offline driver. Source archives must already be present.
set -eu
[ "$#" = 4 ] || { echo "usage: $0 G0 TINYCC_SOURCE ARCHIVE_DIR NEW_DIR" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd -P)
umask 077
mkdir -- "$4"
out=$(cd "$4" && pwd -P)
sh "$here/tinycc.sh" "$1" "$2" "$out/tinycc"
bash "$here/gcc.sh" "$out/tinycc" "$3/binutils-2.40.tar.xz" \
    "$3/gcc-core-4.0.4.tar.bz2" "$out/toolchain"
bash "$here/musl.sh" "$out/toolchain" "$3/musl-1.2.5.tar.gz" "$out/musl"
sh "$here/../tests/roundtrip.sh" "$out"
"$out/toolchain/gcc" -dumpversion
"$out/musl/sample"
