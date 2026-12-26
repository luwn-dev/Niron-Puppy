#!/bin/bash
# Apache-2.0. Build a static target sysroot with the bootstrapped GCC.
set -eu
[ "$#" = 3 ] || { echo "usage: $0 GCC_DIR musl-1.2.5.tar.gz NEW_DIR" >&2; exit 2; }
gccdir=$(cd "$1" && pwd -P)
archive=$(realpath "$2")
root=$(cd "$(dirname "$0")/.." && pwd -P)
jobs=${PUPPY_JOBS:-4}
[[ $jobs =~ ^[1-9][0-9]?$ ]] || exit 2
umask 077
mkdir -- "$3"
cd -- "$3"
base=$(pwd -P)
[[ $base =~ ^/[a-zA-Z0-9_./+-]+$ ]] || exit 2
(cd "$gccdir/c/gcc" && sha256sum -c ../../SHA256SUMS)
unset CFLAGS CPPFLAGS LDFLAGS MAKEFLAGS MAKEFILES CPATH COMPILER_PATH LIBRARY_PATH
export LC_ALL=C PATH="$gccdir/bin:$gccdir/path" CC="$gccdir/gcc" AR=ar RANLIB=ranlib
cp "$archive" musl-1.2.5.tar.gz
echo 'a9a118bbe84d8764da0ea0d28b3ab3fae8477fc7e4085d90102b8596fc7c75e4  musl-1.2.5.tar.gz' | sha256sum -c -
tar -xzf musl-1.2.5.tar.gz
mkdir obj
(
    cd obj
    ../musl-1.2.5/configure --prefix=/ --disable-shared --disable-wrapper &&
    make -j"$jobs" &&
    make DESTDIR="$base/sysroot" install
) > musl.log 2>&1 || { tail -30 musl.log >&2; exit 1; }
# Keep this toolchain together. Use the actual archive path so the glibc
# search directories in the historical compiler cannot substitute libc.
cat > static-cc <<END
#!/bin/sh
set -eu
d=\$(CDPATH= cd -- "\$(dirname "\$0")" && pwd)/sysroot
exec "$CC" -nostdinc -isystem "\$d/include" -static -nostdlib -Wl,-z,noexecstack \\
    "\$d/lib/crt1.o" "\$d/lib/crti.o" "\$@" -Wl,--start-group "\$d/lib/libc.a" -lgcc \\
    -Wl,--end-group "\$d/lib/crtn.o"
END
chmod +x static-cc
./static-cc -O2 "$root/tests/libc.c" -o sample
readelf -l sample > headers.txt
if grep -Eq 'INTERP|DYNAMIC' headers.txt; then exit 1; fi
[ "$(./sample)" = 'Puppy 42' ]
sha256sum sysroot/lib/libc.a sample > SHA256SUMS
cat SHA256SUMS
echo "Ready: $base/static-cc"
