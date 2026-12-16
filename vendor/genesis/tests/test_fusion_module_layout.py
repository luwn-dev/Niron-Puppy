"""Audit the native L1 layout stage and its composition with L0."""
import hashlib
import random
import struct
import subprocess
import tempfile
from pathlib import Path

from test_fusion_link import oracle, req, run
from test_g1c import ROOT, materialize, run as pipe_run

MAGIC = b"NIRONM1\0"


def bundle(modules, base=0, budget=1 << 20):
    return b"".join([
        MAGIC,
        struct.pack("<5Q", budget, base, len(modules),
                    sum(len(symbols) for _, _, symbols, _ in modules),
                    sum(len(patches) for _, _, _, patches in modules)),
        b"".join(struct.pack("<4Q", len(code), align, len(symbols), len(patches))
                 for code, align, symbols, patches in modules),
        b"".join(struct.pack("<Q", symbol)
                 for _, _, symbols, _ in modules for symbol in symbols),
        b"".join(struct.pack("<3Q", *patch)
                 for _, _, _, patches in modules for patch in patches),
        b"".join(code for code, _, _, _ in modules),
    ])


def reference(modules, base):
    flat, definitions, fixups = bytearray(), [], []
    for code, align, symbols, patches in modules:
        flat.extend(bytes((-(base + len(flat))) % align))
        start = len(flat)
        flat.extend(code)
        definitions.extend(start + symbol for symbol in symbols)
        fixups.extend((start + pos, symbol, kind) for pos, symbol, kind in patches)
    return bytes(flat), definitions, fixups


def check_layout(layout, modules, base=0, budget=1 << 20):
    flat, symbols, patches = reference(modules, base)
    request = req(flat, symbols, patches, base, budget)
    assert run(layout, bundle(modules, base, budget)) == (0, request)
    return request, oracle(flat, symbols, patches, base)


def fixture(folder, nas, layout, linker):
    caller = subprocess.check_output([nas, "0"], input=b"e8 00 00 00 00 c3\n")
    callee = subprocess.check_output([nas, "0"], input=b"b8 2a 00 00 00 c3\n")
    modules = [(caller, 1, [0] * 512, [(1, 512, 1)]),
               (callee, 131072, [0], []),
               (bytes(8), 8, [], [(0, 512, 0)])]
    base, payload_offset = 0x400000, 131072
    manifest, expected = check_layout(layout, modules, base + payload_offset)
    result, image = run(linker, manifest)
    assert result == 0 and image == expected and len(image) == 131088

    # Native entry calls into the assembled caller, which calls the second module.
    stub = b"\xe8" + struct.pack("<i", payload_offset - 125) + bytes.fromhex("89c7 b83c000000 0f05")
    length = payload_offset + len(image)
    elf = struct.pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01" + bytes(9),
                      2, 62, 1, base + 120, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    segment = struct.pack("<II6Q", 1, 5, 0, base, base, length, length, 4096)
    program = materialize(folder / "program", (elf + segment + stub).ljust(payload_offset, b"\0") + image)
    assert pipe_run(program, b"") == (42, b"")


def main():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        source = ROOT / "fusion/modules/x86_64-linux"
        image = bytes.fromhex(source.with_suffix(".hex").read_text())
        assert len(image) == 1219
        assert hashlib.sha256(image).hexdigest() == "530923fc7a5141fdea140e0e82622bde703b2377e4415040299e040998311b6a"
        obj, audit = folder / "audit.o", folder / "audit"
        subprocess.run(["as", "--64", "-o", obj, source.with_suffix(".S")], check=True)
        assert not subprocess.check_output(["nm", "-u", obj]).strip()
        subprocess.run(["objcopy", "-O", "binary", "-j", ".text", obj, audit], check=True)
        assert audit.read_bytes() == image

        def tool(name, path):
            return materialize(folder / name, bytes.fromhex((ROOT / path).read_text()))

        seed = tool("seed", "genesis/seed/x86_64-linux.hex")
        nas = tool("nas", "unified/x86_64-linux.hex")
        linker = tool("linker", "fusion/link/x86_64-linux.hex")
        assert pipe_run(seed, source.with_suffix(".hex").read_bytes()) == (0, image)
        native = subprocess.run([nas, "0"], input=source.with_suffix(".nas0").read_bytes(),
                                capture_output=True, timeout=15)
        assert (native.returncode, native.stdout) == (0, image)
        layout = materialize(folder / "layout", image)

        check_layout(layout, [])
        check_layout(layout, [(b"", 1, [0], []), (b"", 64, [0], [])], base=3)
        check_layout(layout, [(b"x", 1, [0, 1], [])] * 600)
        check_layout(layout, [(bytes(1 << 20), 1, [], [])])
        check_layout(layout, [(b"", 1, [0], [])], base=(1 << 64) - 1)
        for kind in range(1, 19):
            modules = [(bytes(8), 4, [0], [(0, 1, kind)]),
                       (bytes(4), 4, [0], [(0, 0, kind)])]
            manifest, expected = check_layout(layout, modules)
            assert run(linker, manifest) == (0, expected)
        fixture(folder, nas, layout, linker)

        rng = random.Random(187)
        for _ in range(256):
            count = rng.randrange(1, 24)
            modules = [(rng.randbytes(rng.randrange(8, 96)), 1 << rng.randrange(9),
                        [0], [(0, rng.randrange(count), rng.choice([0, 1]))])
                       for _ in range(count)]
            manifest, expected = check_layout(layout, modules, rng.randrange(1024))
            assert run(linker, manifest) == (0, expected)

        valid = bundle([(bytes(8), 1, [8], [(0, 0, 0)])])
        for end in range(len(valid)):
            assert run(layout, valid[:end]) == (2, b"")
        assert pipe_run(layout, valid) == (1, b"")
        for invalid in (b"\0" + valid[1:], valid + b"x",
                        bundle([(b"x", 0, [], [])]),
                        bundle([(b"x", 3, [], [])]),
                        bundle([(b"x", 1, [2], [])]),
                        bundle([(b"x", 1, [0], [(0, 1, 2)])]),
                        bundle([(b"x", 1, [0], [(0, 0, 19)])]),
                        bundle([(bytes(8), 1, [0], [(0, 0, 0), (7, 0, 2)])]),
                        bundle([(bytes(4), 1, [0], [(0, 0, 0)]), (bytes(4), 1, [], [])]),
                        valid[:24] + struct.pack("<Q", 0) + valid[32:],
                        valid[:64] + struct.pack("<Q", 0) + valid[72:],
                        valid[:64] + struct.pack("<Q", 2) + valid[72:]):
            assert run(layout, invalid) == (2, b"")
        for limit in (bundle([(b"x", 1, [], [])], budget=0),
                      bundle([(b"", 2, [], [])], base=(1 << 64) - 1),
                      bundle([(b"x", 1, [], [])], base=(1 << 64) - 1),
                      bundle([(b"", 1 << 63, [], [])], base=1, budget=(1 << 64) - 1),
                      MAGIC + struct.pack("<5Q", 0, 0, 1 << 63, 0, 0)):
            assert run(layout, limit) == (3, b"")
        with tempfile.TemporaryFile() as inp, open("/dev/full", "wb") as full:
            inp.write(valid)
            inp.seek(0)
            assert subprocess.run([layout], stdin=inp, stdout=full, timeout=15).returncode == 1
        # L1 accepts a structurally valid manifest whose displacement fails in L0.
        malformed_range = [(b"\0", 1, [], [(0, 0, 2)]), (b"\0", 512, [0], [])]
        status, manifest = run(layout, bundle(malformed_range))
        assert status == 0 and run(linker, manifest) == (2, b"")
        print("NiCE-Fusion L1: native reproduction, 256 differential bundles, "
              "all relocation kinds, 600 modules, 1 MiB and native cross-module call passed")


if __name__ == "__main__":
    main()
