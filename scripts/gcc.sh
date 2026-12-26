#!/bin/bash
# Apache-2.0. Hosted Linux amd64 bootstrap from an existing Puppy TinyCC tree.
set -eu
[ "$#" = 4 ] || { echo "usage: $0 TINYCC_DIR binutils-2.40.tar.xz gcc-core-4.0.4.tar.bz2 NEW_DIR" >&2; exit 2; }
t=$(cd "$1" && pwd -P)
binarchive=$(realpath "$2")
archive=$(realpath "$3")
root=$(cd "$(dirname "$0")/.." && pwd -P)
jobs=${PUPPY_JOBS:-4}
[[ $jobs =~ ^[1-9][0-9]?$ ]] || exit 2
umask 077
mkdir -- "$4"
cd -- "$4"
base=$(pwd -P)
for path in "$base" "$t"; do
    [[ $path =~ ^/[a-zA-Z0-9_./+-]+$ ]] || { echo 'Use simple build paths' >&2; exit 2; }
done
unset CDPATH GCC_EXEC_PREFIX COMPILER_PATH LIBRARY_PATH CPATH CPLUS_INCLUDE_PATH \
    LD_PRELOAD LD_LIBRARY_PATH MAKEFLAGS MFLAGS MAKEFILES CONFIG_SITE \
    CC CXX CPP AS LD AR NM RANLIB CFLAGS CXXFLAGS CPPFLAGS LDFLAGS
export LC_ALL=C CONFIG_SHELL=/bin/bash C_INCLUDE_PATH=/usr/include/x86_64-linux-gnu
test -x "$t/tcc"
(cd "$t/d" && sha256sum -c ../SHA256SUMS)
"$t/tcc" -v
cp "$archive" gcc-core-4.0.4.tar.bz2
echo 'e9bf58c761a4f988311aef6b41f12fd5c7e51d09477468fb73826aecc1be32e7  gcc-core-4.0.4.tar.bz2' | sha256sum -c -
tar -xjf gcc-core-4.0.4.tar.bz2
# Adapt the private extraction only. TinyCC requires an explicit incomplete
# array declaration. Current glibc names the signal context ucontext_t.
cpu=gcc-4.0.4/gcc/config/i386
sed -i '912s/^const /extern const /' "$cpu/i386.c"
grep -q '^extern const struct attribute_spec ix86_attribute_table' "$cpu/i386.c"
sed -i 's/struct ucontext\>/ucontext_t/g' "$cpu/linux-unwind.h"
# Keep the host C and C++ toolchains out of the command search path.
mkdir path
for name in bash sh env dirname basename pwd whoami uname hostname arch test expr \
    echo printf head tail cmp find cat tr cut sed awk mawk grep egrep fgrep sort \
    uniq mkdir rmdir ls cp mv rm touch chmod ln readlink realpath stat tee true \
    false sleep wc diff file make tar gzip gunzip bzip2 date install dd od xargs \
    xz cksum sha256sum \
    md5sum id getconf ps perl patch du df link unlink join paste expand fold split \
    comm ed m4 which; do
    if [ -x "/usr/bin/$name" ]; then ln -s "/usr/bin/$name" "path/$name"; fi
done
export PATH="$base/path"
cp "$binarchive" binutils-2.40.tar.xz
echo '0f8a4c272d7f17f369ded10a4aca28b8e304828e95526da482b0ccc4dfc9d8e1  binutils-2.40.tar.xz' | sha256sum -c -
tar -xf binutils-2.40.tar.xz
bash "$root/scripts/binutils.sh" "$t" "$base" "$jobs"
export PATH="$base/bin:$base/path"
# GCC 4 searches /usr/bin before PATH during its assembler probes.
export AS="$base/bin/as" LD="$base/bin/ld" NM="$base/bin/nm"
export CONFIGURED_AS_FOR_TARGET="$AS" CONFIGURED_LD_FOR_TARGET="$LD"
export CONFIGURED_NM_FOR_TARGET="$NM"
make_driver() {
    cat > "$1" <<END
#!/bin/sh
set -eu
d=\$(CDPATH= cd -- "\$(dirname "\$0")" && pwd)
export PATH="\$d/bin:\$PATH"
d=\$d/$2/gcc
export C_INCLUDE_PATH=/usr/include/x86_64-linux-gnu
exec "\$d/xgcc" -B"\$d/" -B"\$d/../../bin/" -B/usr/lib/x86_64-linux-gnu/ "\$@"
END
    chmod +x "$1"
}
CC="$t/tcc"
for stage in a b c; do
    echo "Building GCC 4.0.4 stage $stage with $CC"
    mkdir "$stage"
    cd "$stage"
    export CC CC_FOR_BUILD="$CC" CFLAGS=-O0 CFLAGS_FOR_BUILD=-O0 CPP="$CC -E"
    log="$base/$stage.log"
    /bin/bash ../gcc-4.0.4/configure --prefix=/opt/puppy-gcc --disable-bootstrap \
        --disable-multilib --disable-nls --enable-languages=c --disable-shared \
        --disable-libmudflap --disable-werror --disable-checking --disable-threads \
        --with-gnu-as --with-gnu-ld > "$log" 2>&1 ||
        { tail -40 "$log" >&2; exit 1; }
    make -j"$jobs" all-gcc MAKEINFO=true LIBGCC2_DEBUG_CFLAGS=-g0 >> "$log" 2>&1 ||
        { tail -40 "$log" >&2; exit 1; }
    cd ..
    grep -Fxq "gcc_cv_as=$AS" "$stage/gcc/config.log"
    grep -Fxq "gcc_cv_ld=$LD" "$stage/gcc/config.log"
    make_driver "gcc-$stage" "$stage"
    CC="$base/gcc-$stage"
    [ "$("$CC" -dumpversion)" = 4.0.4 ]
    "$CC" -O2 "$t/tests/hello.c" -o "$stage/hello"
    [ "$("$stage/hello")" = 'Puppy to TinyCC' ]
done
for file in xgcc cc1 cpp collect2 libgcc.a crtbegin.o crtend.o crtbeginS.o crtendS.o; do
    cmp "b/gcc/$file" "c/gcc/$file"
done
(cd c/gcc && sha256sum xgcc cc1 cpp collect2 libgcc.a) > SHA256SUMS
cat SHA256SUMS
sh "$root/tests/gcc.sh" "$base" "$t"
cp gcc-c gcc
echo "Ready: $base/gcc"
