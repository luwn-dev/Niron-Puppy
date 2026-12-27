# Niron-Puppy

Puppy bootstraps a C compiler toolchain on Linux x86-64 from a [220-byte program](bootstrap/g0.S) and source inputs. It does not require the Niron language.

## Status

[Build without installed tools through Core D](docs/LITE.md)

**Linux x86-64 reaches GCC 4.0.4 (C) and static musl 1.2.5.**
The default path starts with an independently materialized 220-byte G0.

1. G0 decodes Unified NAS. NAS assembles Rung, Rung builds Pilot and Pilot compiles Core from C. Core builds the separate preprocessor.
2. Puppy translates TinyCC 0.9.27 and writes its first executable directly.
3. TinyCC builds GNU binutils 2.40 and GCC 4.0.4. GCC rebuilds itself twice.
4. GCC builds static musl and a fresh Puppy Core. That Core reproduces
   the native compiler and bridge tools byte for byte.

[Full offline build and checks](docs/GCC.md) · [G0 and NAS profiles](docs/PROFILES.md)

This is a hosted bootstrap. The first TinyCC uses the system loader and
glibc. The GNU builds still use shell utilities, make and development
files from the host. See the [known mixed ABI failure](docs/GCC.md#results-and-limitations).

[Reproduce and inspect the stages](docs/NATIVE.md) · [C90 / C99-lite goals](docs/DIALECT_C90_C99LITE.md) · [Roadmap](docs/ROADMAP_TO_GCC.md)

## Continuous checks

[GitHub Actions](https://github.com/luwn-dev/Niron-Puppy/actions) runs
seed, reference and Core tests on pull requests and pushes to main.
Puppy Core also builds the hosted toolchain on main, weekly and on
manual dispatch. Open the run summary for the final steps and hashes.
Hosted logs and manifests are retained as artifacts for seven days.
The workflows have read-only repository permissions. Releases are manual.

Rebuilding the same bytes is evidence of repeatability. It cannot rule
out a shared error or a self-propagating compiler modification.
See [next milestones and comparison criteria](docs/ROADMAP_TO_GCC.md).

## Repository layout

- `vendor/genesis/`: canonical pinned G0, NAS0–3, Unified NAS, F1-C/F2, U0/U1, producer/linker, Windows builder, NiCE, tests and docs.
- `vendor/sdo/`: optional native core, Crystal and frontend references with independent tests; retains its own Genesis dependency for those tests.
- `seed/` and `stage0/`: preserved compatibility paths.
- `scripts/bootstrap.sh`, `fixtures/`: imported native Linux x64 smoke/bootstrap chain.

## Try the current Linux x86-64 bootstrap

Materialize the initial audited HEX seed using an independently trusted byte writer (Python is an optional development convenience, not a required stage):

```sh
mkdir -p build
python3 -c "from pathlib import Path; Path('build/g0').write_bytes(bytes.fromhex(Path('bootstrap/g0.hex').read_text()))"
chmod +x build/g0
sh scripts/native-core.sh build/g0 build/native
sha256sum build/native/core-b build/native/core-c build/native/core-d
```

To build TinyCC from the same G0 on Debian amd64 with glibc
development files, run the following from the Puppy root.

```sh
git clone --branch release_0_9_27 --depth 1 https://github.com/TinyCC/tinycc.git ../tinycc-0.9.27
sh scripts/tinycc.sh build/g0 ../tinycc-0.9.27 build/tinycc
build/tinycc/tcc -v
build/tinycc/tcc -run build/tinycc/tests/hello.c
```

See [TinyCC build and audit](docs/TINYCC.md) for the source hashes,
host requirements, optional comparison against GCC and known limitations.
After [preparing the three source archives](docs/GCC.md#from-a-trusted-checkout)
in build/sources, run the complete chain in a fresh directory.

```sh
bash scripts/to-gcc.sh build/g0 ../tinycc-0.9.27 build/sources build/out
build/out/toolchain/gcc -dumpversion
build/out/musl/static-cc -O2 tests/libc.c -o build/static-demo
build/static-demo
```

Use a fresh output directory for each run. The older scripts/bootstrap.sh
still exercises the separate Genesis linking smoke tests. The developer
command `sh scripts/puppy-chain.sh all` additionally checks a host build.

See [chain](chain.md), [known gaps](MISSING.md), [import provenance and licenses](THIRD_PARTY.md) and [agent rules](AGENTS.md). Original upstream tests and independent assembly audits are under vendor/.

Licensed under the [Apache License 2.0](LICENSE), like the other Niron projects. Imported source notices and provenance are preserved (see [licenses](THIRD_PARTY.md)).

