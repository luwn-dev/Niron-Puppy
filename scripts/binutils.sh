#!/bin/bash
# Apache-2.0. Internal step for scripts/gcc.sh using verified binutils sources.
set -eu
t=$1
base=$2
jobs=$3
cd "$base"
mkdir bu bin
echo "Building GNU binutils 2.40 with Puppy TinyCC"
# TinyCC's ar creates an indexed archive. No separate ranlib is needed.
cat > path/ar <<END
#!/bin/sh
exec "$t/tcc" -ar "\$@"
END
chmod +x path/ar
cd bu
export CC="$t/tcc" CC_FOR_BUILD="$t/tcc" CFLAGS=-O0 CPP="$t/tcc -E"
export CXX=false CXX_FOR_BUILD=false CXXCPP="$CPP -x c" NM=false NM_FOR_BUILD=false
export AR=ar RANLIB=true AR_FOR_BUILD=ar RANLIB_FOR_BUILD=true
log="$base/binutils.log"
../binutils-2.40/configure --prefix=/opt/puppy-binutils --disable-dependency-tracking \
    --disable-werror --disable-nls --disable-shared --disable-gdb --disable-sim \
    --disable-gold --disable-plugins --without-system-zlib --without-zstd \
    --disable-gprof --disable-gprofng --disable-libctf --disable-gdbserver \
    --enable-deterministic-archives > "$log" 2>&1 || { tail -40 "$log" >&2; exit 1; }
make -j"$jobs" MAKEINFO=true all-gas all-binutils all-ld >> "$log" 2>&1 ||
    { tail -40 "$log" >&2; exit 1; }
for item in as:gas/as-new ld:ld/ld-new nm:binutils/nm-new strip:binutils/strip-new \
    ar:binutils/ar ranlib:binutils/ranlib objdump:binutils/objdump \
    objcopy:binutils/objcopy readelf:binutils/readelf size:binutils/size \
    strings:binutils/strings; do
    dest="$base/bin/${item%:*}"
    cp "${item#*:}" "$dest"
    "$dest" --version | grep '2\.40' >/dev/null
done
