# Niron-Puppy

**From bytes to GCC.** Independent native compiler bootstrap research in the Niron ecosystem. Puppy is not a Niron/SDO compiler and does not require the Niron language.

## Status

**Linux x86-64** supports a reproducible native path from a supplied G0
to a self-compiling C subset compiler and a small preprocessor.
G0 → Unified NAS → Rung → Pilot → Core A → B → C → preprocessed D.
Core B, C and D match byte for byte. A separate [hosted stage](docs/TINYCC.md)
builds **TinyCC 0.9.27** from upstream source without an installed C compiler.
TinyCC rebuilds itself three times and the driver checks that the binaries,
objects and runtime archives match. The first link needs GNU as, ld and
glibc development files. GCC remains a future target.

[Reproduce and inspect the stages](docs/NATIVE.md) · [C90 / C99-lite goals](docs/DIALECT_C90_C99LITE.md) · [Roadmap](docs/ROADMAP_TO_GCC.md)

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
sh scripts/native-core.sh build/g0 build/native
sha256sum build/native/core-b build/native/core-c build/native/core-d
```

To build TinyCC from the same G0 on Debian amd64 with binutils and glibc
development files, run the following from the Puppy root.

```sh
git clone --branch release_0_9_27 --depth 1 https://github.com/TinyCC/tinycc.git ../tinycc-0.9.27
sh scripts/tinycc.sh build/g0 ../tinycc-0.9.27 build/tinycc
build/tinycc/tcc -v
build/tinycc/tcc -run build/tinycc/tests/hello.c
```

See [TinyCC build and audit](docs/TINYCC.md) for the source hashes,
host requirements, optional comparison against GCC and known limitations.
Use a fresh output directory for each run. The older scripts/bootstrap.sh
still exercises the separate Genesis linking smoke tests. The developer
command `sh scripts/puppy-chain.sh all` additionally checks a host build.

See [chain](chain.md), [known gaps](MISSING.md), [import provenance and licenses](THIRD_PARTY.md) and [agent rules](AGENTS.md). Original upstream tests and independent assembly audits are under vendor/.

Licensed under the [Apache License 2.0](LICENSE), like the other Niron projects. Imported source notices and provenance are preserved (see [licenses](THIRD_PARTY.md)).

