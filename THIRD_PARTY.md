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

## External GNU and musl build targets

The following archives are separate build inputs. [The offline build](docs/GCC.md)
checks each digest before extraction. No source archive or generated tool
is added to the Puppy repository. Preserve the upstream terms, copyright
notices and source material for each component when packaging outputs.

| Archive | SHA-256 | Notices in the extracted tree |
| --- | --- | --- |
| [binutils-2.40.tar.xz](https://ftp.gnu.org/gnu/binutils/binutils-2.40.tar.xz) | `0f8a4c272d7f17f369ded10a4aca28b8e304828e95526da482b0ccc4dfc9d8e1` | COPYING, COPYING3 and component license files |
| [gcc-core-4.0.4.tar.bz2](https://ftp.gnu.org/gnu/gcc/gcc-4.0.4/gcc-core-4.0.4.tar.bz2) | `e9bf58c761a4f988311aef6b41f12fd5c7e51d09477468fb73826aecc1be32e7` | COPYING, COPYING.LIB and component notices |
| [musl-1.2.5.tar.gz](https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.5.orig.tar.gz) | `a9a118bbe84d8764da0ea0d28b3ab3fae8477fc7e4085d90102b8596fc7c75e4` | COPYRIGHT |

The two GCC compatibility edits are applied by scripts/gcc.sh to a
private extraction. They mark a forward declaration extern and change
the Linux signal context type spelling to ucontext_t. The scripts keep
the unmodified archives alongside the working copies.

Puppy modified the imported scripts/bootstrap.sh to check either strict
seed (242 or 250 bytes). The Puppy trial bootstrap/g0.S and its matching
bootstrap/g0.hex derive from the Apache-2.0 Genesis experimental x86-64
seed in the pinned snapshot. Puppy changed initialization, shared I/O,
comment handling and digit pairing. See docs/GENESIS_PROPOSALS.md.
