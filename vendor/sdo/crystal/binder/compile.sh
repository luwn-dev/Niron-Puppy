#!/bin/sh
# Offline native Crystal pipeline. No Python or hosted compiler required.
set -eu
if [ "$#" -ne 7 ]; then
    echo "usage: compile.sh ir|named x|a G0 INPUT BUDGET_FILE|- SECTIONS OUTPUT" >&2
    exit 2
fi
mode=$1 target=$2 seed=$3 input=$4 budget=$5 sections=$6 output=$7
case "$mode" in ir|named) ;; *) exit 2 ;; esac
case "$target" in x|a) ;; *) exit 2 ;; esac
case "$seed" in */*) ;; *) seed=./$seed ;; esac
[ -f "$seed" ] && [ -x "$seed" ] && [ -f "$input" ] && [ -f "$sections" ] || exit 2
[ ! -d "$output" ] || exit 2
for f in "$seed" "$input" "$sections"; do
    if [ "$f" -ef "$output" ]; then exit 2; fi
done
if [ "$mode" = ir ]; then
    [ -f "$budget" ] || exit 2
    if [ "$budget" -ef "$output" ]; then exit 2; fi
else
    [ "$budget" = - ] || exit 2
fi
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
dir=$(dirname -- "$output")
# Same filesystem as the output for rename; new private directory.
work=$(mktemp -d -- "$dir/.niron.XXXXXXXX")
trap 'rm -rf -- "$work"' 0
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
materialize() {
    "$seed" < "$root/$1/x86_64-linux.hex" > "$work/$2"
    chmod 700 "$work/$2"
}
materialize crystal/binder binder
materialize genesis/fusion/producer/sort p2
materialize genesis/fusion/producer/indexed p1
materialize genesis/fusion/modules l1
materialize genesis/fusion/link l0
materialize crystal/stream_elf elf
if [ "$mode" = ir ]; then
    materialize crystal/direct_reg d1
    "$work/d1" < "$input" > "$work/code"
    "$work/binder" e "$target" < "$work/code" 3< "$input" 4< "$budget" > "$work/named"
else
    "$work/binder" p "$target" < "$input" > "$work/named"
fi
"$work/p2" < "$work/named" 1<> "$work/indexed"
"$work/p1" < "$work/indexed" > "$work/modules"
"$work/l1" < "$work/modules" > "$work/manifest"
"$work/l0" < "$work/manifest" > "$work/linked"
"$work/binder" f "$target" < "$work/manifest" 3< "$work/linked" 4< "$sections" > "$work/request"
"$work/elf" < "$work/request" > "$work/program"
chmod 755 "$work/program"
mv -fT -- "$work/program" "$output"
