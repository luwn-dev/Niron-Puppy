"""Independent test harness: native bootstrap plus assembler oracle."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile
import struct

ROOT = Path(__file__).resolve().parents[1]
G = ROOT / "genesis"
REGS = ["rax", "rcx", "rdx", "rbx", "rsp", "rbp", "rsi", "rdi"] + [f"r{i}" for i in range(8, 16)]


def run(path, data):
    p = sp.run([str(path)], input=data, capture_output=True, timeout=15)
    return p.returncode, p.stdout


def execute(path, data):
    code, output = run(path, data)
    assert code == 0, (path, code, data[:80])
    return output


def materialize(path, data):
    path.write_bytes(data)
    path.chmod(0o755)
    return path


def elf_text(path):
    """Extract .text from the independent AArch64 assembler's ELF64 object."""
    data = path.read_bytes()
    assert data[:6] == b"\x7fELF\x02\x01"
    shoff = struct.unpack_from("<Q", data, 40)[0]
    entsize, count, names_index = struct.unpack_from("<HHH", data, 58)
    assert entsize == 64 and 0 < count and names_index < count
    assert shoff + count * entsize <= len(data)

    def section(i):
        name = struct.unpack_from("<I", data, shoff + i * entsize)[0]
        offset, size = struct.unpack_from("<QQ", data, shoff + i * entsize + 24)
        return name, offset, size

    _, offset, size = section(names_index)
    assert offset + size <= len(data)
    names = data[offset:offset + size]
    for i in range(count):
        name, offset, size = section(i)
        if names[name:name + 6] == b".text\0":
            assert offset + size <= len(data)
            return data[offset:offset + size]
    raise AssertionError("missing .text")


def verify_encodings(nas2, folder, arch):
    source, asm = [], []
    def add(token, ins):
        source.append(token)
        asm.append(ins)
    if arch == "x64":
        for op in ("mov", "add", "sub", "xor", "and", "or", "cmp"):
            for i, dst in enumerate(REGS):
                for j, src in enumerate(REGS):
                    add(f"x64.{op}:r{i},r{j}", f"{op} {dst}, {src}")
        for i, dst in enumerate(REGS):
            for value in (0, 1, 0x123456789abcdef, 0xffffffffffffffff):
                add(f"x64.movi:r{i},{value:016x}", f"movabs {dst}, {value}")
    else:
        for op in ("add", "sub", "xor", "and", "or"):
            real = {"xor": "eor", "or": "orr"}.get(op, op)
            for i in range(31):
                for j in range(31):
                    k = (i + j) % 31
                    add(f"a64.{op}:x{i},x{j},x{k}", f"{real} x{i}, x{j}, x{k}")
        for i in range(31):
            for value in (0, 1, 0xffff):
                add(f"a64.movi:x{i},{value:04x}", f"movz x{i}, #{value}")
            for op in ("add", "sub"):
                for value in (0, 1, 0xfff):
                    j = (i + 1) % 31
                    add(f"a64.{op}i:x{i},x{j},{value:03x}", f"{op} x{i}, x{j}, #{value}")
    for start in range(0, len(source), 500):
        f, obj, raw = (folder / x for x in ("oracle.S", "oracle.o", "oracle.bin"))
        f.write_text((".intel_syntax noprefix\n" if arch == "x64" else "") +
                     ".text\n" + "\n".join(asm[start:start+500]) + "\n")
        if arch == "x64":
            sp.run(["as", "--64", "-o", str(obj), str(f)], check=True)
            sp.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(raw)], check=True)
        else:
            sp.run(["clang", "--target=aarch64-linux-gnu", "-c", str(f), "-o", str(obj)], check=True)
            raw.write_bytes(elf_text(obj))
        actual = bytes.fromhex(execute(nas2, " ".join(source[start:start+500]).encode()).decode())
        assert actual == raw.read_bytes(), (arch, start)
    print(arch, len(source), "instruction encodings match oracle")


def main():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        seed = materialize(folder / "seed", bytes.fromhex((G / "seed/x86_64-linux.hex").read_text()))
        nas0 = materialize(folder / "nas0", execute(seed, (G / "assembler/x86_64-linux.hex").read_bytes()))
        nas1 = materialize(folder / "nas1", execute(seed, (G / "nas1/x86_64-linux.hex").read_bytes()))
        expected = execute(seed, (G / "nas2/x86_64-linux.hex").read_bytes())
        assert len(expected) == 1443
        assert hashlib.sha256(expected).hexdigest() == "62e23b0ed5bc719b704bd56d0c7641f2d4b413750c516820dccc2b0ebbb8c448"
        nas2 = materialize(folder / "nas2", expected)
        source = (G / "nas2/x86_64-linux.nas2").read_bytes()
        for generation in range(1, 4):
            actual = execute(nas0, execute(nas1, execute(nas2, source)))
            assert actual == expected, (generation, len(actual))
            nas2 = materialize(folder / f"nas2-{generation}", actual)
        for data in ("x64.add:r16,r0", "x64.add:r00,r1", "x64.add:r0,r1,",
                     "a64.add:x31,x0,x0", "a64.add:x0,x1,x2x", "x64.movi:r0,1",
                     "a64.addi:x0,x0,1000", "a64.movi:x0,gggg", "x64.add:r0,", "x64.add:r0,r99"):
            assert run(nas2, data.encode()) == (2, b""), data
        for data, code in ((" " * 65536, 0), (" " * 65537, 3),
                           ("a64.add:x0,x0,x0 " * 5500, 3),
                           ("x64.movi:r0,0000000000000000 " * 2184, 0),
                           ("x64.movi:r0,0000000000000000 " * 2185, 3)):
            status, output = run(nas2, data.encode())
            assert status == code and (code == 0 or not output), (len(data), status)
        assert execute(nas2, b":start # ignore\nnop jmp8:start a64.ret") == b":start nop jmp8:start a64.ret "
        for arch in ("x64", "a64"):
            verify_encodings(nas2, folder, arch)
        demo = (ROOT / "examples/genesis_add42.nas2").read_bytes()
        program = materialize(folder / "add42", execute(nas0, execute(nas1, execute(nas2, demo))))
        assert run(program, b"") == (42, b"")
    print("G1c: native three-generation bootstrap, operand checks, executable and oracle tests passed")


if __name__ == "__main__":
    main()
