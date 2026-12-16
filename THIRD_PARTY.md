# Imported source licenses and provenance

Puppy-authored code and documentation are licensed under Apache-2.0, matching Genesis, SDO and Bootstrap. Imported files retain their original Apache-2.0 license, copyright and source notices. Preserve upstream license files and provenance.

| Upstream | Pinned commit | Imported location |
|---|---|---|
| luwn-dev/Niron-Genesis | `92e2b2c3855625e777e7602d13adebde2e8256a8` | `vendor/genesis/` (complete snapshot), `seed/`, `stage0/{fast,simd,nas1,nas2,nas3,fusion/direct}/` (compatibility copies) |
| luwn-dev/Niron-SDO | `d1670c35b0d480297a0fd5dc5b3d419f01ffa0ba` | `vendor/sdo/` (selected native tools, historical Genesis dependency, examples, docs and native tests) |
| luwn-dev/Niron-Bootstrap | `06b54cf5d4e82d30be49c14144505d3656ddaf48` | `scripts/bootstrap.sh`, `fixtures/` |

Genesis snapshot contains archive/ and research/ only to preserve upstream audit/benchmark fixtures; they are not required stages. SDO retains its own pinned Genesis subtree for its native regression tests; it is not the canonical Puppy Genesis. Selected SDO docs may reference upstream-only research or release files. The two omitted SDO research test scripts are test_purr_data.py and test_sec.py. The Bootstrap script runs against the canonical Puppy Genesis snapshot, not the older Bootstrap vendor pin. Local integration must be tested separately.

See `vendor/genesis/LICENSE`, `vendor/sdo/LICENSE`, `licenses/Niron-Bootstrap.txt`. All imports are regular tracked files; no submodule or network access is required.
