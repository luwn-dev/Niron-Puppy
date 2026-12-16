# Niron-Puppy

**From bytes to GCC.** Independent native compiler bootstrap research in the Niron ecosystem. Puppy is not a Niron/SDO compiler and does not require the Niron language.

## Status

Imported, pinned Genesis tools and optional SDO native references. Puppy C compiler, TCC bridge, and full GCC bootstrap are not implemented yet.

- `vendor/genesis/`: canonical pinned G0, NAS0–3, Unified NAS, F1-C/F2, U0/U1, producer/linker, Windows builder, NiCE, tests and docs.
- `vendor/sdo/`: optional native core, Crystal and frontend references with independent tests; retains its own Genesis dependency for those tests.
- `seed/` and `stage0/`: preserved compatibility paths.
- `scripts/bootstrap.sh`, `fixtures/`: imported native Linux x64 smoke/bootstrap chain.

## Try the current Linux x86-64 bootstrap

Materialize the initial audited HEX seed using an independently trusted byte writer (Python is an optional development convenience, not a required stage):

```sh
mkdir -p build
python3 -c "from pathlib import Path; Path('build/g0').write_bytes(bytes.fromhex(Path('vendor/genesis/genesis/seed/x86_64-linux.hex').read_text()))"
chmod +x build/g0
sh scripts/bootstrap.sh build/g0 build/stages
(cd build/stages && sha256sum -c SHA256SUMS)
```

The chain verifies NAS self-reproduction, native module producer/layout/relocator images, two linking paths and an exit-42 smoke executable. It does NOT build Puppy or GCC. Reruns require a new output directory.

See [chain](chain.md), [known gaps](MISSING.md), [import provenance and licenses](THIRD_PARTY.md) and [agent rules](AGENTS.md). Original upstream tests and independent assembly audits are under vendor/.

Licensed under the [Apache License 2.0](LICENSE), like the other Niron projects. Imported source notices and provenance are preserved (see [licenses](THIRD_PARTY.md)).
