"""Experimental fused frontend: independent ELF oracle and differential audit."""
import argparse
import hashlib
from pathlib import Path
import random
import shutil
import struct
import subprocess as sp
import tempfile
import time

HEADER = b"flow main() -> u64 pure { yield "
MASK = (1 << 64) - 1
ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "frontend/seed"


def elf(target, value):
    if target == "x":
        code = b"\x48\xbf" + struct.pack("<Q", value) + b"\xb8\x3c\0\0\0\x0f\x05"
        machine = 62
    else:
        code = struct.pack("<IIIIQ", 0x58000080, 0xd2800ba8, 0xd4000001, 0xd503201f, value)
        machine = 183
    size = 120 + len(code)
    ident = b"\x7fELF\x02\x01\x01" + bytes(9)
    hdr = struct.pack("<16sHHIQQQIHHHHHH", ident, 2, machine, 1, 0x400078, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    phdr = struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
    return hdr + phdr + code


def oracle(data, target, keywords=False):
    if len(data) > 4096:
        return 3, b"", b""
    pos = 0

    def skip():
        nonlocal pos
        while pos < len(data):
            if data[pos] in b" \t\n\v\f\r":
                pos += 1
            elif data[pos:pos+2] == b"//":
                end = data.find(b"\n", pos+2)
                pos = len(data) if end < 0 else end+1
            else:
                break

    def expect(token, word=False):
        nonlocal pos
        skip()
        if not data.startswith(token, pos):
            raise ValueError
        pos += len(token)
        if word and pos < len(data) and data[pos] in b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_":
            raise ValueError

    def decimal():
        nonlocal pos
        skip()
        if pos == len(data) or not 48 <= data[pos] <= 57:
            raise ValueError
        n = 0
        while pos < len(data) and 48 <= data[pos] <= 57:
            n = n*10 + data[pos]-48
            if n > MASK:
                raise ValueError
            pos += 1
        return n

    try:
        for t, w in ((b"flow", True), (b"main", True), (b"(", False),
                     (b")", False), (b"->", False), (b"u64", True),
                     (b"pure", True), (b"{", False)):
            expect(t, w)
        skip()
        start = pos
        while pos < len(data) and data[pos] in b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_":
            pos += 1
        kw = data[start:pos]
        if kw not in ((b"yield", b"next", b"rtrn", b"cnt", b"count", b"bark") if keywords else (b"yield",)):
            raise ValueError

        def bark(value):
            skip()
            if pos < len(data) and data[pos] == 59:
                expect(b";")
                return value
            value = decimal()
            expect(b";")
            return value

        if kw == b"bark":
            val = bark(0)
            expect(b"}")
            skip()
            if pos != len(data):
                raise ValueError
            return 0, elf(target, val), b""

        val = decimal()
        while True:
            skip()
            if pos == len(data):
                raise ValueError
            if keywords and data.startswith(b"bark", pos):
                expect(b"bark", True)
                val = bark(val)
                break
            op = data[pos]
            pos += 1
            if op == 59:
                break
            if op not in (43, 45):
                raise ValueError
            n = decimal()
            val = (val + (n if op == 43 else -n)) & MASK
        expect(b"}")
        skip()
        if pos != len(data):
            raise ValueError
        return 0, elf(target, val), b""
    except ValueError:
        return 2, b"", b""


def main(args):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        binary = tmp / "fused"
        obj = tmp / "fused.o"
        sp.run(["as", "--64", "-o", str(obj), str(args.source)], check=True)
        assert not sp.check_output(["nm", "-u", str(obj)]).strip()
        sp.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(binary)], check=True)
        binary.chmod(0o755)
        if args.hex:
            assert binary.read_bytes() == bytes.fromhex(args.hex.read_text())
        count = 0

        def run(exe, data, target):
            p = sp.run([str(exe), target], input=data, capture_output=True, timeout=5)
            return p.returncode, p.stdout, p.stderr

        def check(data, code=None, value=None, target="x", compare=True):
            nonlocal count
            actual = run(binary, data, target)
            assert actual == oracle(data, target, args.keywords), (data[:80], target, actual)
            if args.baseline and compare:
                assert actual == run(args.baseline.resolve(), data, target), (data[:80], target, actual)
            if code is not None:
                assert actual == (code, elf(target, value) if code == 0 else b"", b""), (data[:80], target, actual)
            count += 1

        rng = random.Random(2026)
        for _ in range(500):
            nums = [rng.randrange(1 << 64) for _ in range(rng.randrange(1, 20))]
            ops = [rng.choice([b"+", b"-"]) for _ in nums[1:]]
            src = HEADER + str(nums[0]).encode()
            result = nums[0]
            for n, op in zip(nums[1:], ops):
                src += b" // line\n" + op + b"\t" + str(n).encode()
                result = (result + (n if op == b"+" else -n)) & MASK
            src += b"; } // trailing"
            for target in ("x", "a"):
                check(src, 0, result, target)
        valid = HEADER + b"42; }"
        for target in ("x", "a"):
            check(valid + b" " * (4096 - len(valid)), 0, 42, target)
            check(valid + b" " * (4097 - len(valid)), 3, target=target)
            check(valid + b" " * (1024*1024 - len(valid)), 3, target=target)
            for s in (b"", b"flowmain() -> u64 pure { yield 1; }",
                      HEADER+b"18446744073709551616; }", HEADER+b"-1; }",
                      HEADER+b"1++2; }", HEADER+b"1*2; }", HEADER+b"1/2; }",
                      valid+b"\0", valid+b"/", HEADER+b"1xyz; }",
                      HEADER+b"1; // }", HEADER+b"1", HEADER+b"1 + ; }"):
                check(s, 2, target=target)
            for i in range(256):
                ch = bytes([i])
                for s in (ch+valid, HEADER+ch+b"42; }", HEADER+b"42"+ch+b"; }",
                          valid+ch, b"//"+ch+b"\n"+valid):
                    check(s, target=target)
        # A retired alias must be rejected in both profiles without emitting bytes.
        for target in ("x", "a"):
            check(b"flow main() -> u64 pure { " + bytes.fromhex("63756e74") + b" 42; }",
                  2, target=target, compare=False)
        if args.keywords:
            for target in ("x", "a"):
                for kw in (b"yield", b"next", b"rtrn", b"cnt", b"count"):
                    for i in range(50):
                        a, b = rng.randrange(1 << 64), rng.randrange(1 << 64)
                        check(b"flow main() -> u64 pure { " + kw + b" " + str(a).encode() +
                              b" + " + str(b).encode() + b"; }", 0, (a+b)&MASK, target, False)
                    for suffix in (b"x", b"0", b"_", b"Z"):
                        check(b"flow main() -> u64 pure { " + kw + suffix + b" 7; }", 2, target=target, compare=False)
                for body, result in ((b"bark;", 0), (b"bark 42 ;",42), (b"yield 5+1 bark;",6),
                                     (b"yield 5+1 bark 42;",42), (b"cnt 1-2 bark;",MASK),
                                     (b"bark 18446744073709551615;",MASK)):
                    check(b"flow main() -> u64 pure { "+body+b" }",0,result,target,False)
                for body in (b"barking 2;", b"yield 5 bark +1;", b"yield 5 bark 2+3;",
                             b"bark 18446744073709551616;", b"bark", b"bark 42", b"bark 1; yield 2;",
                             b"yield 5 barked;", b"bark_ 1;"):
                    check(b"flow main() -> u64 pure { "+body+b" }",2,target=target,compare=False)
        for argv in ([], [""], ["xx"], ["z"], ["x", "a"]):
            p = sp.run([str(binary), *argv], input=valid, capture_output=True)
            assert (p.returncode, p.stdout, p.stderr) == (2, b"", b"")
        with open("/dev/full", "wb") as full:
            assert sp.run([str(binary), "x"], input=valid, stdout=full).returncode == 1

        # Actual fragmented pipe reads, not injected fake read bytes.
        p = sp.Popen([str(binary), "x"], stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.PIPE)
        for i in range(0, len(valid), 3):
            p.stdin.write(valid[i:i+3])
            p.stdin.flush()
            time.sleep(.002)
        p.stdin.close()
        p.stdin = None
        out, err = p.communicate(timeout=5)
        assert (p.returncode, out, err) == (0, elf("x", 42), b"")

        app = tmp / "app"
        app.write_bytes(run(binary, valid, "x")[1])
        app.chmod(0o755)
        assert sp.run([str(app)]).returncode == 42
        if args.arm_output:
            args.arm_output.write_bytes(run(binary, valid, "a")[1])
            args.arm_output.chmod(0o755)
        if args.inject:
            assert shutil.which("strace")
            for injection, status, expected in (
                ("read:error=EINTR:when=1", 0, elf("x",42)),
                ("write:error=EINTR:when=1", 0, elf("x",42)),
                ("read:error=EIO:when=1", 1, b""),
                ("write:error=EIO:when=1", 1, b""),
                ("write:retval=0:when=1", 1, b""),
                # strace skips the first write, returns 1; remaining bytes must be exact.
                ("write:retval=1:when=1", 0, elf("x",42)[1:]),
            ):
                p = sp.run(["strace","-qq","-o",str(tmp/"trace"),"-e","inject="+injection,
                            str(binary),"x"],input=valid,capture_output=True,timeout=5)
                assert (p.returncode,p.stdout,p.stderr)==(status,expected,b""),(injection,p)
        print(f"fused: {len(binary.read_bytes())} bytes; SHA256 {hashlib.sha256(binary.read_bytes()).hexdigest()}; {count} cases; native x64 and I/O checks passed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=SEED/"fused-x86_64-linux.S")
    ap.add_argument("--hex", type=Path)
    ap.add_argument("--baseline", type=Path)
    ap.add_argument("--arm-output", type=Path)
    ap.add_argument("--inject", action="store_true")
    ap.add_argument("--keywords", action="store_true")
    main(ap.parse_args())
