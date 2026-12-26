#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
    printf 'Usage: %s /path/to/g0 /path/to/new-output-directory\n' "$0" >&2
    exit 2
fi

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
seed=$1
case "$seed" in /*) ;; *) seed=$PWD/$seed ;; esac
output=$2
case "$output" in /*) ;; *) output=$PWD/$output ;; esac
if [ -e "$output" ] || [ -L "$output" ]; then
    printf 'Output already exists: %s\n' "$output" >&2
    exit 1
fi

genesis=$root/vendor/genesis
fixture=$root/fixtures
staging=$(mktemp -d -- "$(dirname -- "$output")/.niron-bootstrap.XXXXXXXX")
trap 'rm -rf -- "$staging"' EXIT
trap 'exit 1' HUP INT TERM
cd -- "$staging"

# Puppy adaptation. Preserve the old Genesis smoke input for older callers.
case $(wc -c < "$seed") in
    250) source_hex=$genesis/genesis/seed/x86_64-linux.hex ;;
    242) source_hex=$genesis/genesis/seed/experimental/x86_64-linux.hex ;;
    *) echo "Expected a 242 or 250 byte G0" >&2; exit 2 ;;
esac
"$seed" < "$source_hex" > g0
cmp -- "$seed" g0
"$seed" < "$genesis/unified/x86_64-linux.hex" > nas
chmod +x nas
./nas 0 < "$genesis/unified/x86_64-linux.nas0" > nas.rebuilt
cmp -- nas nas.rebuilt
rm -- nas.rebuilt

build_stage() {
    source=$1
    binary=$2
    ./nas 0 < "$source.nas0" > "$binary"
    "$seed" < "$source.hex" > "$binary.expected"
    cmp -- "$binary" "$binary.expected"
    rm -- "$binary.expected"
}
build_stage "$genesis/fusion/producer/x86_64-linux" nice-producer
build_stage "$genesis/fusion/producer/indexed/x86_64-linux" nice-indexed
build_stage "$genesis/fusion/producer/sort/x86_64-linux" nice-sort
build_stage "$genesis/fusion/modules/x86_64-linux" nice-layout
build_stage "$genesis/fusion/link/x86_64-linux" nice-link

chmod +x g0 nice-producer nice-indexed nice-sort nice-layout nice-link
for unit in bundle named-bundle elf-header entry callee; do
    ./nas 0 < "$fixture/$unit.nas0" > "$unit.bin"
done
cat -- bundle.bin elf-header.bin entry.bin callee.bin > modules.bin
./nice-layout < modules.bin > manifest.bin
./nice-link < manifest.bin > linked-42
chmod +x linked-42

# Independently resolve names through P0 and P2/P1, then compare the
# machine image to the original indexed-module bootstrap.
cat -- named-bundle.bin elf-header.bin entry.bin callee.bin > named.bin
./nice-producer < named.bin > named-baseline.bin
./nice-sort < named.bin 1<> sorted.bin
./nice-indexed < sorted.bin > named-indexed.bin
cmp -- named-baseline.bin named-indexed.bin
./nice-layout < named-indexed.bin > named-manifest.bin
./nice-link < named-manifest.bin > named-linked-42
cmp -- linked-42 named-linked-42

status=0
./linked-42 > smoke.stdout || status=$?
if [ "$status" -ne 42 ] || [ -s smoke.stdout ]; then
    printf 'Linked smoke-test failed (exit %s, expected 42 and empty stdout)\n' "$status" >&2
    exit 1
fi
rm -- bundle.bin named-bundle.bin elf-header.bin entry.bin callee.bin modules.bin manifest.bin smoke.stdout
rm -- named.bin named-baseline.bin sorted.bin named-indexed.bin named-manifest.bin named-linked-42
sha256sum -- g0 nas nice-producer nice-indexed nice-sort nice-layout nice-link linked-42 > SHA256SUMS

# Keep partial builds private and preserve a destination published concurrently.
cd -- "$(dirname -- "$output")"
mv -T -n -- "$staging" "$output"
if [ -d "$staging" ]; then
    printf 'Output appeared during bootstrap: %s\n' "$output" >&2
    exit 1
fi
