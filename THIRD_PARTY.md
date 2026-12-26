# Imported source licenses and provenance

Puppy-authored code and documentation are licensed under Apache-2.0, matching Genesis, SDO and Bootstrap. Imported files retain their original Apache-2.0 license, copyright and source notices. Preserve upstream license files and provenance.

| Upstream | Pinned commit | Imported location |
|---|---|---|
| luwn-dev/Niron-Genesis | `92e2b2c3855625e777e7602d13adebde2e8256a8` | `vendor/genesis/` (complete snapshot), `seed/`, `stage0/{fast,simd,nas1,nas2,nas3,fusion/direct}/` (compatibility copies) |
| luwn-dev/Niron-SDO | `d1670c35b0d480297a0fd5dc5b3d419f01ffa0ba` | `vendor/sdo/` (selected native tools, historical Genesis dependency, examples, docs and native tests) |
| luwn-dev/Niron-Bootstrap | `06b54cf5d4e82d30be49c14144505d3656ddaf48` | `scripts/bootstrap.sh`, `fixtures/` |

Genesis snapshot contains archive/ and research/ only to preserve upstream audit/benchmark fixtures; they are not required stages. SDO retains its own pinned Genesis subtree for its native regression tests; it is not the canonical Puppy Genesis. Selected SDO docs may reference upstream-only research or release files. The two omitted SDO research test scripts are test_purr_data.py and test_sec.py. The Bootstrap script runs against the canonical Puppy Genesis snapshot, not the older Bootstrap vendor pin. Local integration must be tested separately.

See `vendor/genesis/LICENSE`, `vendor/sdo/LICENSE`, `licenses/Niron-Bootstrap.txt`. All three imports are tracked files. No submodule or network access is required for them.

## External TinyCC build target

The [hosted build](docs/TINYCC.md) takes a separate checkout of
[TinyCC 0.9.27](https://github.com/TinyCC/tinycc/tree/release_0_9_27).
The Puppy repository contains an original translator, host declarations,
scripts and a [manifest](bridge/tinycc/sources.sha256). TinyCC source and
binaries are kept outside the tracked tree. The build copies the listed
upstream files, including COPYING, to the output directory and supplies
a Puppy configuration. Preserve upstream notices and observe the terms
for each component when distributing any generated compiler or runtime.
Puppy's Apache-2.0 license covers the Puppy additions only.
