#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Experimental typed source frontend, independent typed IR checker, Crystal pipeline.
set -eu
[ "$#" -eq 4 ] || { echo "usage: compile.sh x|a G0 SOURCE OUTPUT" >&2; exit 2; }
target=$1 seed=$2 source=$3 output=$4
case "$target" in x|a) ;; *) exit 2;; esac
case "$seed" in */*) ;; *) seed=./$seed;; esac
[ -f "$seed" ] && [ -x "$seed" ] && [ -f "$source" ] && [ ! -d "$output" ] || exit 2
if [ "$seed" -ef "$output" ] || [ "$source" -ef "$output" ]; then exit 2; fi
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
dir=$(dirname -- "$output")
work=$(mktemp -d -- "$dir/.niron-source.XXXXXXXX")
trap 'rm -rf -- "$work"' 0
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
"$seed" < "$root/frontend/typed_v2/x86_64-linux.hex" > "$work/frontend"
chmod 700 "$work/frontend"
"$work/frontend" < "$source" > "$work/typed"
"$seed" < "$root/crystal/typed_ir_v2/x86_64-linux.hex" > "$work/lower"
chmod 700 "$work/lower"
"$work/lower" "$target" < "$work/typed" > "$work/ir"
# 16 MiB image budget, minimal nonempty RO/BSS sections.
printf '\000\000\000\001\000\000\000\000' > "$work/budget"
printf '\001\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\001\000\000\000\000\000\000\000\000' > "$work/sections"
sh "$root/crystal/binder/compile.sh" ir "$target" "$seed" "$work/ir" "$work/budget" "$work/sections" "$work/program"
mv -fT -- "$work/program" "$output"
