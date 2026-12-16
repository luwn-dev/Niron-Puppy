"""Build the shared U0 PE audit image; compare its native Windows behavior."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import random
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PORT = ROOT / "host/windows"


def b64(data):
    return base64.b64encode(data).decode("ascii")


def invoke(exe, args, data):
    p = sp.run([str(exe), *args], input=data, capture_output=True, timeout=20)
    return p.returncode, p.stdout


def image(source):
    return bytes.fromhex(source.read_text())


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        assembly = folder / "port.S"
        assembly.write_bytes(sp.check_output(["python3", str(PORT / "generate.py")]))
        obj = folder / "port.o"
        sp.run(["as", "--64", "-o", str(obj), str(assembly)], check=True)
        assert not sp.check_output(["nm", "-u", str(obj)]).strip()
        pe = out / "nas-u0.exe"
        sp.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(pe)], check=True)
        raw = pe.read_bytes()
        assert len(raw) == 0x2400 and raw[:2] == b"MZ"
        canonical = PORT / "x86_64-windows.hex"
        if canonical.exists():
            assert image(canonical) == raw, "canonical PE differs from source audit"
        print("PE_SHA256", hashlib.sha256(raw).hexdigest(), flush=True)
        print("PE_HEX_BEGIN", flush=True)
        for offset in range(0, len(raw), 32):
            print("PEHEX", raw[offset:offset+32].hex(" "), flush=True)
        print("PE_HEX_END", flush=True)
        linux = folder / "nas"
        linux.write_bytes(image(ROOT / "fusion/direct/x86_64-linux.hex"))
        linux.chmod(0o700)
        seed_hex = ROOT / "genesis/seed/x86_64-windows.hex"
        (out / "seed.hex").write_bytes(seed_hex.read_bytes())
        rng = random.Random(137)
        data = [b"", b" ", b"\0", b"ff", b"0", b"0g", b"# comment\n",
                b"@00 ^00", b"@01 EB !02 AA @02 E9 %01 &02",
                b":a :a", b"jmp:missing", b":a jmp8:a",
                b"a64.b.eq:end a64.nop :end",
                b" "*65536, b" "*65537, b"00 "*21845, b"00 "*21846,
                b"ret "*16384, b"ret "*16385,
                b"@01"+b"%01"*16384, b"@01"+b"%01"*16385,
                b" ".join(f"{n:02x}".encode() for n in range(256)),
                b" ".join(f":L{n}".encode() for n in range(257)),
                b"x64.movi:r15,ffffffffffffffff x64.ld:r0,r4,ff232000",
                b"a64.ld:x0,sp,0008 a64.addi:x0,x1,001 a64.ret"]
        data += [p.read_bytes() for p in (ROOT / "examples").glob("*.nas*")]
        for d in ("unified", "fusion/direct", "fusion/link", "fusion/producer/sort"):
            data.append((ROOT / d / "x86_64-linux.nas0").read_bytes())
        atoms = [b"00", b"FF", b"ret", b"nop", b":a", b"jmp:a",
                 b"x64.movi:r15,000000000000002a", b"x64.add:r0,r1",
                 b"a64.addi:x0,x1,001", b"x64.ld:r0,r4,00000000",
                 b"a64.ld:x0,sp,0008"]
        for _ in range(70):
            value = b" ".join(rng.choices(atoms, k=rng.randrange(40)))
            data.append(value)
            if value:
                i = rng.randrange(len(value))
                data.append(value[:i] + bytes([rng.randrange(256)]) + value[i+1:])
        for n in range(248,256):
            data += [bytes([n]), bytes([n,0]), bytes([n,35]), bytes([n,255])+b" ret"]
        cases = []
        for args, inp in [([],b""), ([""],b""), (["A"],b""), (["aa"],b""), (["0","1"],b"")]+[
            ([mode], inp) for inp in data for mode in ("0","1","2","3","a")
        ]:
            status, expected = invoke(linux,args,inp)
            cases.append([args,b64(inp),status,b64(expected)])
        (out / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
        print("Linux reference cases", len(cases))


def windows(out):
    with tempfile.TemporaryDirectory(prefix="niron host ") as tmp:
        folder = Path(tmp)
        seed = folder / "seed.exe"
        seed.write_bytes(image(out / "seed.hex"))
        expected = (out / "nas-u0.exe").read_bytes()
        encoded = " ".join(f"{v:02x}" for v in expected).encode()
        # Real Windows G0 creates the executable; no Linux executable is run.
        status, raw = invoke(seed, [], encoded)
        assert (status,raw) == (0,expected)
        exe = folder / "nas u0.exe"
        exe.write_bytes(raw)
        assert invoke(exe,["0"],encoded) == (0,expected)
        count = 0
        for args, source, status, wanted in json.loads((out / "cases.json").read_text()):
            data = base64.b64decode(source)
            actual = invoke(exe,args,data)
            assert actual == (status,base64.b64decode(wanted)), (args, data[:80], actual[0],status,actual[1][:32])
            count += 1
        # The file input path is a normal binary handle, not a pipe.
        inp, result = folder / "source", folder / "output"
        inp.write_bytes(b"00 ff")
        with inp.open("rb") as f, result.open("wb") as w:
            p = sp.run([str(exe),"0"],stdin=f,stdout=w,timeout=10)
        assert p.returncode==0 and result.read_bytes()==b"\0\xff"
        # Broken output pipe must not be reported as successful.
        p = sp.Popen([str(exe),"0"],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL)
        p.stdout.close()
        p.stdin.write(b"00 ff")
        p.stdin.close()
        assert p.wait(timeout=10)==1
        print("Native Windows NAS: G0 and NAS0 reproduction, binary handles, closed output and",count,"differential cases")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("build","windows"))
    p.add_argument("folder", type=Path)
    a = p.parse_args()
    (build if a.mode=="build" else windows)(a.folder)
