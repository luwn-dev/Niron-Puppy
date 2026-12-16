"""Test the complete native NAS1 -> NAS0 bootstrap and bounds."""
import hashlib
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
G0 = ROOT / "genesis" / "seed"
G1 = ROOT / "genesis" / "assembler"
NAS1 = ROOT / "genesis" / "nas1"


def run(path, data):
    p = subprocess.run([str(path)], input=data, capture_output=True, timeout=15)
    return p.returncode, p.stdout


def execute(path, data):
    code, output = run(path, data)
    assert code == 0, (path, code, data[:80])
    return output


def materialize(path, data):
    path.write_bytes(data)
    path.chmod(0o755)
    return path


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        seed = materialize(tmp / "seed", bytes.fromhex((G0 / "x86_64-linux.hex").read_text()))
        nas0 = materialize(tmp / "nas0", execute(seed, (G1 / "x86_64-linux.hex").read_bytes()))
        expected = execute(seed, (NAS1 / "x86_64-linux.hex").read_bytes())
        assert len(expected) == 1344
        assert hashlib.sha256(expected).hexdigest() == "418520102954cdb601da88ea631a51937ead481293433362df1827dd54d4dfc1"
        nas1 = materialize(tmp / "nas1", expected)
        source = (NAS1 / "x86_64-linux.nas1").read_bytes()
        for generation in range(1, 4):
            actual = execute(nas0, execute(nas1, source))
            assert actual == expected, (generation, len(actual))
            nas1 = materialize(tmp / f"nas1-{generation}", actual)
        assert execute(nas0, execute(nas1, b":start a64.b:end a64.nop :end a64.bl:start")) == bytes.fromhex("02000014 1f2003d5 feffff97")
        for bad in (b"a64.b:missing", b"00 a64.b:end :end", b"a64.b:end 00 :end"):
            assert run(nas0, execute(nas1, bad)) == (2, b""), bad
        cases = [
            (b":start nop jmp8:end aa :end ret &start a64.ret", 0, b"@00 90 eb !01 aa @01 c3 &00 c0 03 5f d6 "),
            (b"jmp:future :future ret", 0, b"e9 %00 @00 c3 "),
            (b"jmp:", 2, b""),
            (b":9bad", 2, b""),
            (b":" + b"x" * 32, 2, b""),
            (b" ".join(b":n%d" % i for i in range(257)), 3, b""),
            (b"nop " * 16385, 3, b""),
            (b"a64.ret " * 6000, 3, b""),
            (b" " * 65536, 0, b""),
            (b" " * 65537, 3, b""),
            (b":Foo :foo %Foo %foo", 0, b"@00 @01 %00 %01 "),
            (b"00#comment\nret", 0, b"00 c3 "),
            (b":" + b"x" * 31, 0, b"@00 "),
            (b" ".join(b":n%d" % i for i in range(256)), 0,
             b"".join(b"@%02x " % i for i in range(256))),
            (b"a64.ret " * 5461, 0, b"c0 03 5f d6 " * 5461),
            (b"nopx", 2, b""),
        ]
        for data, code, output in cases:
            assert run(nas1, data) == (code, output), data[:40]
        for data in (b":name :name", b"jmp:missing",
                     b"jmp8:end " + b"00 " * 128 + b":end"):
            assert run(nas0, execute(nas1, data)) == (2, b""), data[:40]
        assert execute(nas0, execute(nas1, b":start nop jmp8:end aa :end ret &start a64.ret")) == bytes.fromhex("90 eb 01 aa c3 00 00 00 00 c0 03 5f d6")
        assert execute(nas0, execute(nas1, b"a64.nop a64.svc0 a64.ret")) == bytes.fromhex("1f2003d5 010000d4 c0035fd6")
        # A complete executable, assembled through both native stages.
        # The ELF headers still use explicit bytes: no format generator yet.
        hello = (ROOT / "examples" / "genesis_exit42.nas1").read_bytes()
        program = materialize(tmp / "exit42", execute(nas0, execute(nas1, hello)))
        assert run(program, b"") == (42, b"")
    print("G1b: three native generations, named symbols, mnemonics, bounds and ELF execution passed")


if __name__ == "__main__":
    main()
