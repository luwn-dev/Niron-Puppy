"""Independent native frontend grammar/IR oracle and offline Crystal integration."""
import argparse
import hashlib
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "frontend/seed"
HEADER = b"flow main() -> u64 pure { yield "
MASK = (1 << 64) - 1

def materialize(path, hexfile):
    path.write_bytes(bytes.fromhex(hexfile.read_text()))
    path.chmod(0o755)
    return path

def expected(target, numbers, ops):
    out = bytearray(target.encode() + bytes(8))
    out += b"\1" + struct.pack("<Q", numbers[0])
    for n, op in zip(numbers[1:], ops):
        out += b"\1" + struct.pack("<Q", n) + bytes([2 if op == b"+" else 3])
    return bytes(out + b"\0")

def main(output, execute_arm):
    if execute_arm:
        app = output / "source-seed-arm"
        app.chmod(0o755)
        assert sp.run([str(app.resolve())]).returncode == 42
        print("Source seed ARM64 program native execution passed")
        return
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        frontend = materialize(tmp / "frontend", SEED / "x86_64-linux.hex")
        assert len(frontend.read_bytes()) == 797
        assert hashlib.sha256(frontend.read_bytes()).hexdigest() == "7c75773f7007edc075fdf52e3d6d843bab4177c59e17e025ffbcbf1981135a4c"
        g0 = materialize(tmp / "g0", ROOT / "genesis/seed/x86_64-linux.hex")
        nas = materialize(tmp / "nas", ROOT / "genesis/assembler/x86_64-linux.hex")
        assert sp.check_output([str(g0)], input=(SEED / "x86_64-linux.hex").read_bytes()) == frontend.read_bytes()
        assert sp.check_output([str(nas)], input=(SEED / "x86_64-linux.nas0").read_bytes()) == frontend.read_bytes()
        sp.run(["as", "--64", "-o", str(tmp / "a.o"), str(SEED / "x86_64-linux.S")], check=True)
        assert not sp.check_output(["nm","-u",str(tmp / "a.o")]).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(tmp / "a.o"),str(tmp / "audit")], check=True)
        assert (tmp / "audit").read_bytes() == frontend.read_bytes()
        def check(data, code=0, wire=b"", target="x"):
            r = sp.run([str(frontend),target],input=data,capture_output=True,timeout=10)
            assert (r.returncode,r.stdout) == (code,wire),(data[:100],r.returncode,r.stdout[:100])
        rng = random.Random(2026)
        for i in range(500):
            numbers = [rng.randrange(1 << 64) for _ in range(rng.randrange(1,20))]
            ops = [rng.choice([b"+",b"-"]) for _ in numbers[1:]]
            source = HEADER + str(numbers[0]).encode()
            for n,op in zip(numbers[1:],ops):
                source += b" // line\n" + op + b"\t" + str(n).encode()
            source += b"; } // trailing"
            for target in ("x","a"):
                check(source,wire=expected(target,numbers,ops),target=target)
        good = HEADER + b"1; }"
        check(good + b" "*(4096-len(good)), wire=expected("x",[1],[]))
        check(good + b" "*(4097-len(good)), code=3)
        n = 1900
        check(HEADER+b"1"+b"+1"*(n-1)+b";}", wire=expected("x",[1]*n,[b"+"]*(n-1)))
        for data in (b"", b"flowmain() -> u64 pure { yield 1; }",
                     b"flow main()->u64pure { yield 1; }", HEADER+b"18446744073709551616; }",
                     HEADER+b"-1; }", HEADER+b"1++2; }", HEADER+b"1*2; }",
                     HEADER+b"1/2; }", HEADER+b"1; }x", HEADER+b"1; }\0",
                     HEADER+b"1; }/", HEADER+b"1xyz; }", HEADER+b"1; // }",
                     HEADER+b"1", HEADER+b"1 + ; }"):
            check(data,code=2)
        for args in ([],[""],["xx"],["z"],["x","a"]):
            r=sp.run([str(frontend),*args],input=good,capture_output=True)
            assert (r.returncode,r.stdout)==(2,b"")
        with open("/dev/full","wb") as full:
            assert sp.run([str(frontend),"x"],input=good,stdout=full).returncode == 1
        driver = ["sh",str(SEED/"compile.sh")]
        source = tmp/"main.nir"
        app=tmp/"app"
        for expr, status in ((b"19+23",42),(b"1-2+5",4),(b"18446744073709551615+2",1)):
            source.write_bytes(HEADER+expr+b"; }")
            sp.run(driver+["x",str(g0),str(source),str(app)],check=True)
            assert sp.run([str(app)]).returncode==status
        source.write_bytes((ROOT/"examples/source42.nir").read_bytes())
        sp.run(driver+["a",str(g0),str(source),str(output/"source-seed-arm")],check=True)
        sp.run(driver+["x",str(g0),str(source),str(app)],check=True)
        before=app.read_bytes()
        sp.run(driver+["x",str(g0),str(source),str(app)],check=True)
        assert before==app.read_bytes()
        source.write_bytes(HEADER+b"1/2; }")
        assert sp.run(driver+["x",str(g0),str(source),str(app)]).returncode==2
        assert before==app.read_bytes()
        assert sp.run(driver+["x",str(g0),str(source),str(source)]).returncode==2
    print("Source seed: symbolic/HEX/audit parity, 1000 IR comparisons, bounds, native ELF, deterministic publication passed")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--execute-arm",action="store_true")
    args=parser.parse_args()
    main(args.output,args.execute_arm)
