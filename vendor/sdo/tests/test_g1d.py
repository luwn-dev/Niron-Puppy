"""Crystal flat executable writer and cross-target execution tests."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
G = ROOT / "genesis"
CR = ROOT / "crystal/formats"
TARGETS = {
    "x86_64-linux": (b"x", "x64", "return42-x86_64-linux"),
    "aarch64-linux": (b"a", "a64", "return42-aarch64-linux"),
    "x86_64-windows": (b"w", "x64", "return42-x86_64-windows.exe"),
}


def run(path, data=b""):
    proc = sp.run([str(path.resolve())], input=data, capture_output=True, timeout=15)
    return proc.returncode, proc.stdout


def execute(path, data):
    code, output = run(path, data)
    assert code == 0, (path, code)
    return output


def materialize(path, data):
    path.write_bytes(data)
    path.chmod(0o755)
    return path


def hex_image(path):
    return bytes.fromhex(path.read_text(encoding="ascii"))


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def u64(data, offset):
    return struct.unpack_from("<Q", data, offset)[0]


def verify_image(target, data, payload):
    if target.endswith("linux"):
        arm = target.startswith("aarch64")
        stub = bytes.fromhex("03000094 a80b80d2 010000d4" if arm else
                             "e809000000 89c7 b83c000000 0f05")
        assert data[:6] == b"\x7fELF\x02\x01"
        assert struct.unpack_from("<H", data, 18)[0] == (183 if arm else 62)
        assert u64(data, 24) == 0x400078 and u64(data, 32) == 64
        assert u64(data, 96) == u64(data, 104) == len(data)
        assert u64(data, 112) == (65536 if arm else 4096)
        assert data[120:] == stub + payload
    else:
        size = 19 + len(payload)
        rva = 0x1000 + ((size + 4095) & -4096)
        stub = (bytes.fromhex("4883ec28 e80a000000 89c1 ff15") +
                struct.pack("<I", rva + 0x38 - 0x1011) + bytes.fromhex("0f0b"))
        assert data[:2] == b"MZ" and u32(data, 0x3c) == 0x80
        assert data[0x80:0x84] == b"PE\0\0"
        assert struct.unpack_from("<H", data, 0x84)[0] == 0x8664
        size = len(stub) + len(payload)
        aligned = (size + 511) & -512
        assert u32(data, 0x190) == size and u32(data, 0x198) == aligned
        assert u32(data, 0x9c) == aligned
        imports = u32(data, 0x1c4)
        assert imports == 512 + aligned and len(data) == imports + 512
        assert data[512:512+size] == stub + payload
        assert not any(data[512+size:imports])
        assert u32(data, 0x1bc) == rva
        assert u32(data, 0xd0) == rva + 0x1000
        assert u32(data, 0x110) == rva and u32(data, 0x168) == rva + 0x38
        assert u32(data, imports) == rva + 0x28
        assert u32(data, imports + 12) == rva + 0x48
        assert u32(data, imports + 16) == rva + 0x38
        assert u64(data, imports + 40) == u64(data, imports + 56) == rva + 0x56
        assert data[imports+72:imports+85] == b"KERNEL32.dll\0"
        assert data[imports+88:imports+100] == b"ExitProcess\0"


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        seed = materialize(folder / "seed", hex_image(G / "seed/x86_64-linux.hex"))
        nas0 = materialize(folder / "nas0", execute(seed, (G / "assembler/x86_64-linux.hex").read_bytes()))
        nas1 = materialize(folder / "nas1", execute(seed, (G / "nas1/x86_64-linux.hex").read_bytes()))
        nas2 = materialize(folder / "nas2", execute(seed, (G / "nas2/x86_64-linux.hex").read_bytes()))
        expected = execute(seed, (CR / "x86_64-linux.hex").read_bytes())
        assert len(expected) == 2407
        assert hashlib.sha256(expected).hexdigest() == "772b9b993a151c30526b7310c08994ada3be17ef44eb4ea6f14364b6e7521069"

        def assemble(data):
            return execute(nas0, execute(nas1, execute(nas2, data)))

        actual = assemble((CR / "x86_64-linux.nas2").read_bytes())
        assert actual == expected
        packer = materialize(folder / "crystal-pack", actual)
        for data, code in ((b"", 2), (b"x", 2), (b"q\xc3", 2),
                           (b"a\x00", 2), (b"w" + b"\xc3"*65501, 3),
                           (b"x" + b"\xc3"*65501, 3)):
            assert run(packer, data) == (code, b""), (len(data), code)
        for target, (mode, arch, name) in TARGETS.items():
            payload = assemble((ROOT / "examples" / f"return42-{arch}.nas2").read_bytes())
            program = execute(packer, mode + payload)
            assert program == execute(packer, mode + payload)
            verify_image(target, program, payload)
            path = materialize(output / name, program)
            if target == "x86_64-linux":
                assert run(path) == (42, b"")
            for n in (4, 492, 496, 512, 4096, 65500):
                body = b"\xc3" * n
                verify_image(target, execute(packer, mode + body), body)
        print("Crystal: native bootstrap, ELF/PE structure, bounds, deterministic builds, Linux execution passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--execute", choices=TARGETS)
    args = parser.parse_args()
    if args.execute:
        assert args.output is not None
        path = args.output / TARGETS[args.execute][2]
        path.chmod(0o755)
        assert run(path) == (42, b"")
        memory = path.with_name(path.name.replace("return42", "memory42"))
        memory.chmod(0o755)
        assert run(memory) == (42, b"")
        loop = path.with_name(path.name.replace("return42", "loop42"))
        loop.chmod(0o755)
        assert run(loop) == (42, b"")
        static = path.with_name(path.name.replace("return42", "static42"))
        static.chmod(0o755)
        assert run(static) == (42, b"")
        zero = path.with_name(path.name.replace("return42", "bss0"))
        zero.chmod(0o755)
        assert run(zero) == (0, b"")
        print(args.execute, "all five generated executables passed")
    elif args.output:
        build(args.output)
    else:
        with tempfile.TemporaryDirectory() as temp:
            build(Path(temp))


if __name__ == "__main__":
    main()
