#!/bin/sh
# Apache-2.0. Linux/glibc amd64 hosted bootstrap. No host C compiler or cpp.
# Usage: sh scripts/tinycc.sh /path/to/g0 /path/to/tinycc-0.9.27 NEW_DIR
set -eu
[ "$#" = 3 ] || { echo "usage: $0 G0 TINYCC_SOURCE NEW_DIR" >&2; exit 2; }
absolute() {
    case "$1" in /*) printf '%s\n' "$1";; *) printf '%s/%s\n' "$PWD" "$1";; esac
}
g0=$(absolute "$1")
upstream=$(absolute "$2")
d=$(absolute "$3")
cd "$(dirname "$0")/.."
umask 077
export LC_ALL=C
crt=${PUPPY_CRT:-/usr/lib/x86_64-linux-gnu}
loader=/lib64/ld-linux-x86-64.so.2
[ -x "$loader" ] && [ -f "$crt/crt1.o" ] || {
    echo 'Linux x86-64 with glibc development files required' >&2
    exit 1
}
mkdir "$d"
src=$d/src
inc=$d/headers
mkdir -p "$src/include" "$src/lib" "$src/tests" "$inc/sys"
manifest=$PWD/bridge/tinycc/sources.sha256
# Work from an isolated snapshot of the exact source inputs. Never edit upstream.
while read -r digest file; do
    cp "$upstream/$file" "$src/$file"
done < "$manifest"
(cd "$src" && sha256sum --quiet -c "$manifest")
echo 'Verified TinyCC release_0_9_27 inputs'
cp bridge/tinycc/host.h "$src/config.h"
# host.h supplies the declarations. These are include sentinels, not libc.
for header in stdlib stdio stdarg string errno math fcntl setjmp time unistd \
              sys/time dlfcn assert sys/mman inttypes; do
    : > "$inc/$header.h"
done
sh scripts/native-core.sh "$g0" "$d/native"
cc=$d/native/core-d
pp=$d/native/pp
"$cc" -o "$d/emit" bridge/tinycc/emit.c
"$pp" -I "$inc" "$src/tcc.c" > "$d/tinycc.i"
"$d/emit" < "$d/tinycc.i" > "$d/tinycc.s"
as --64 -o "$d/tinycc.o" "$d/tinycc.s"
ld -z noexecstack -o "$d/tcc-a" -dynamic-linker "$loader" \
   "$crt/crt1.o" "$crt/crti.o" "$d/tinycc.o" -lc -lm -ldl "$crt/crtn.o"
"$d/tcc-a" -v
# Use invariant input names in ELF file symbols and archive members.
(
cd "$src"
prev=$d/tcc-a
for stage in b c d; do
    target=$d/$stage
    mkdir "$target"
    for file in libtcc1.c va_list.c alloca86_64.S alloca86_64-bt.S; do
        "$prev" -B"$src" -c "lib/$file" -o "$target/${file%.*}.o"
    done
    "$prev" -ar rcs "$target/libtcc1.a" "$target/alloca86_64-bt.o" \
        "$target/alloca86_64.o" "$target/libtcc1.o" "$target/va_list.o"
    "$prev" -B"$target" -nostdinc -I"$src/include" -I"$inc" \
        -c tcc.c -o "$target/tcc.o"
    "$prev" -B"$target" -o "$target/tcc" "$target/tcc.o" -lm -ldl
    "$target/tcc" -v
    prev=$target/tcc
done
)
for file in tcc tcc.o libtcc1.a; do
    cmp "$d/b/$file" "$d/c/$file"
    cmp "$d/c/$file" "$d/d/$file"
done
echo 'TinyCC B/C/D: identical compiler binaries, objects and runtime archives'
(cd "$d/d" && sha256sum tcc tcc.o libtcc1.a) > "$d/SHA256SUMS"
cat "$d/SHA256SUMS"
cp -R "$src/include" "$d/d/include"
cp "$src/tcclib.h" "$d/d/include/"
# Relocatable driver inside the generated tree. Keep upstream source and COPYING.
cat > "$d/driver" <<'DRIVER'
#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
# TinyCC 0.9.27 requires its tool selector before any -B option.
case ${1-} in
    -v|-vv) if [ "$#" = 1 ]; then exec "$root/d/tcc" "$@"; fi ;;
    -ar|-print-search-dirs) exec "$root/d/tcc" "$@" ;;
esac
exec "$root/d/tcc" -B"$root/d" "$@"
DRIVER
chmod +x "$d/driver"
sh tests/tinycc.sh "$d"
cp "$d/driver" "$d/tcc"
echo "Ready: $d/tcc"
