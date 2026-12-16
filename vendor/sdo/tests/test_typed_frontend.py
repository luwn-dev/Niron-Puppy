"""Independent typed source/wire oracle, canonical bootstrap and native output."""
import argparse
import hashlib
from pathlib import Path
import random
import re
import struct
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HEADER = b"NIR1" + bytes(4)
SOURCE = b"flow main() -> u64 pure { "
MASK = (1 << 64) - 1
TOKEN = re.compile(rb"[\x09-\x0d ]+|//[^\n]*|[A-Za-z_][A-Za-z0-9_]*|[0-9]+|->|[(){}:;=+-]")
NAME = re.compile(rb"[A-Za-z_][A-Za-z0-9_]*\Z")
RESERVED = {b"flow", b"main", b"pure", b"u64", b"var", b"yield"}

def rec(op, payload=0, typ=1):
    return struct.pack("<BBQ", op, typ, payload)

def d1(target, n):
    return target + bytes(8) + b"\x01" + struct.pack("<Q", n) + b"\x00"

def tokenize(src):
    pos = 0
    tokens = []
    while pos < len(src):
        m = TOKEN.match(src, pos)
        if not m:
            raise ValueError
        tok = m[0]
        if not (tok[:1] in b"\t\n\v\f\r " or tok.startswith(b"//")):
            tokens.append(tok)
        pos = m.end()
    return tokens

def source_oracle(src):
    if len(src) > 4096:
        return 3, b""
    try:
        tokens = tokenize(src)
        pos = 0
        out = bytearray(HEADER)
        names = {}
        def take():
            nonlocal pos
            if pos == len(tokens):
                raise ValueError
            tok = tokens[pos]
            pos += 1
            return tok
        def exact(s):
            if take() != s:
                raise ValueError
        def name(tok):
            if not NAME.fullmatch(tok):
                raise ValueError
            if len(tok) > 31:
                raise OverflowError
            if tok in RESERVED:
                raise ValueError
            return tok
        def atom():
            tok = take()
            if tok.isdigit():
                n = int(tok)
                if n > MASK:
                    raise ValueError
                out.extend(rec(1,n))
            else:
                tok = name(tok)
                if tok not in names:
                    raise ValueError
                out.extend(rec(5,names[tok]))
        def expr():
            atom()
            while True:
                tok = take()
                if tok == b";":
                    return
                if tok not in (b"+",b"-"):
                    raise ValueError
                atom()
                out.extend(rec(2 if tok == b"+" else 3))
                if len(out) > 32768:
                    raise OverflowError
        for tok in b"flow main ( ) -> u64 pure {".split():
            exact(tok)
        while True:
            tok = take()
            if tok == b"yield":
                expr()
                exact(b"}")
                if pos != len(tokens):
                    raise ValueError
                out.extend(rec(0))
                break
            if tok != b"var":
                raise ValueError
            ident = name(take())
            if ident in names:
                raise ValueError
            if len(names) == 64:
                raise OverflowError
            for tok in (b":", b"u64", b"="):
                exact(tok)
            expr()
            out.extend(rec(4,len(names)))
            names[ident] = len(names)
        if len(out) > 32768:
            raise OverflowError
        return 0, bytes(out)
    except OverflowError:
        return 3, b""
    except (ValueError, IndexError):
        return 2, b""

def wire_oracle(data, target):
    if len(data) > 32768:
        return 3,b""
    if not data.startswith(HEADER):
        return 2,b""
    stack, locals_ = [], []
    for pos in range(8,len(data),10):
        if pos+10 > len(data):
            return 2,b""
        op,typ,v = struct.unpack_from("<BBQ",data,pos)
        if typ != 1:
            return 2,b""
        if op == 1 or op == 5:
            if op == 5:
                if v >= len(locals_):
                    return 2,b""
                v = locals_[v]
            if len(stack) == 64:
                return 3,b""
            stack.append(v)
        elif op == 4:
            if v != len(locals_):
                return 2,b""
            if v == 64:
                return 3,b""
            if len(stack) != 1:
                return 2,b""
            locals_.append(stack.pop())
        elif op in (2,3) and not v:
            if len(stack) < 2:
                return 2,b""
            rhs = stack.pop()
            stack[-1] = (stack[-1] + (rhs if op == 2 else -rhs)) & MASK
        elif op == 0 and not v and len(stack)==1 and pos+10==len(data):
            return 0,d1(target,stack[0])
        else:
            return 2,b""
    return 2,b""

def run(exe, data=b"", args=()):
    r=sp.run([str(exe),*args],input=data,capture_output=True,timeout=10)
    assert r.stderr==b"",r.stderr
    return r.returncode,r.stdout

def materialize(path,data):
    path.write_bytes(data);path.chmod(0o755)
    return path

def build(output):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        seed=materialize(tmp/"g0",bytes.fromhex((ROOT/"genesis/seed/x86_64-linux.hex").read_text()))
        def from_hex(p,name):
            code,img=run(seed,(ROOT/p/"x86_64-linux.hex").read_bytes())
            assert code==0
            return materialize(tmp/name,img)
        nas=from_hex("genesis/assembler","nas")
        direct=from_hex("crystal/direct_reg","d1")
        pack=from_hex("crystal/formats","pack")
        def audited(p,name):
            exe=from_hex(p,name)
            data=exe.read_bytes()
            assert run(nas,(ROOT/p/"x86_64-linux.nas0").read_bytes())==(0,data)
            sp.run(["as","--64","-o",str(tmp/"audit.o"),str(ROOT/p/"x86_64-linux.S")],check=True)
            assert not sp.check_output(["nm","-u",str(tmp/"audit.o")]).strip()
            assert "There are no relocations" in sp.check_output(["readelf","-r",str(tmp/"audit.o")],text=True)
            sp.run(["objcopy","-O","binary","-j",".text",str(tmp/"audit.o"),str(tmp/"audit")],check=True)
            assert (tmp/"audit").read_bytes()==data
            print(name,len(data),"bytes",hashlib.sha256(data).hexdigest())
            return exe
        source=audited("frontend/typed","source")
        lower=audited("crystal/typed_ir","lower")
        rng=random.Random(193)
        nsource=nwire=0
        def check_wire(data,target):
            nonlocal nwire
            got=run(lower,data,(target.decode(),))
            assert got==wire_oracle(data,target),(data[:120],target,got)
            nwire+=1
            return got
        def check_source(data, expected=None):
            nonlocal nsource
            got=run(source,data)
            assert got==source_oracle(data),(data[:120],got)
            nsource+=1
            if expected is not None:
                assert got[0]==0
            if got[0]==0:
                for target in (b"x",b"a"):
                    lowered=check_wire(got[1],target)
                    assert lowered[0]==0
                    if expected is not None:
                        assert lowered==(0,d1(target,expected))
            return got
        good=SOURCE+b"var x: u64 = 20; var y: u64 = x + 2; yield x+y; }"
        check_source(good,42)
        for _ in range(250):
            vals=[]
            src=SOURCE
            def expr():
                v=rng.getrandbits(64)
                data=str(v).encode()
                for _ in range(rng.randrange(6)):
                    op=rng.choice([b"+",b"-"])
                    if vals and rng.randrange(2):
                        idx=rng.randrange(len(vals)); rhs=vals[idx]; tok=f"v{idx}".encode()
                    else:
                        rhs=rng.getrandbits(64);tok=str(rhs).encode()
                    data+=b" // test\n"+op+b" "+tok
                    v=(v+(rhs if op==b"+" else -rhs))&MASK
                return data,v
            for i in range(rng.randrange(9)):
                ex,v=expr()
                src+=f"var v{i}: u64 = ".encode()+ex+b"; "
                vals.append(v)
            ex,v=expr()
            check_source(src+b"yield "+ex+b"; }",v)
        for b in range(256):
            c=bytes([b])
            for s in (c+good, good+c, SOURCE+b"yield "+c+b"1; }",
                      SOURCE+b"var a"+c+b": u64 = 42; yield a; }",
                      b"//"+c+b"\n"+good):
                check_source(s)
        for s in (b"",SOURCE+b"var x: u64 = x; yield x; }",
                  SOURCE+b"var x: u64 = y; var y: u64=1;yield x; }",
                  SOURCE+b"var x: u64 =1;var x: u64=2;yield x; }",
                  SOURCE+b"var x: i64 =1;yield x; }",
                  SOURCE+b"yield 18446744073709551616; }",
                  SOURCE+b"yield 1;var x: u64=2; }",
                  SOURCE+b"yield (1+2); }",
                  SOURCE+b"var x: u64=1; x=2; yield x; }",
                  SOURCE+b"var yield: u64=1; yield 2; }",
                  SOURCE+b"var "+b"a"*32+b": u64=1;yield 2; }"):
            assert check_source(s)[0] in (2,3)
        check_source(good+b" "*(4096-len(good)),42)
        check_source(good+b" "*(4097-len(good)))
        names=b"".join(f"var v{i}: u64={i};".encode() for i in range(64))
        check_source(SOURCE+names+b"yield v63; }",63)
        check_source(SOURCE+names+b"var overflow: u64=0;yield 1; }")
        check_source(SOURCE+b"yield "+b"1+"*1700+b"1; }") # IR cap
        malformed=[b"", HEADER, HEADER+rec(0), HEADER+rec(5,0)+rec(0),
                   HEADER+rec(1,1)+rec(4,1)+rec(0), HEADER+rec(1,1)+rec(4,0)+rec(4,0),
                   HEADER+rec(1,1)+rec(2)+rec(0), HEADER+rec(1,1)+rec(0,1),
                   HEADER+rec(1,1)+rec(0)+b"x", HEADER+rec(1,1,2)+rec(0),
                   HEADER+rec(1,1)+rec(255), HEADER+rec(1,1)*65+rec(0),
                   HEADER+rec(1,1)*64+rec(2)*63+rec(0),
                   HEADER+b"".join(rec(1,i)+rec(4,i) for i in range(65))+rec(1,0)+rec(0),
                   HEADER+rec(1,1)+rec(0)+bytes(32769), HEADER+rec(1,1)+rec(0)[:-1]]
        valid=HEADER+rec(1,42)+rec(0)
        for b in range(256):
            for i in (0,4,8,9,10,18,19,20):
                mutated=bytearray(valid);mutated[i]=b;malformed.append(bytes(mutated))
        for data in malformed:
            for target in (b"x",b"a"):
                check_wire(data,target)
        assert run(source,good,("x",))==(2,b"")
        for args in ((),("z",),("xx",),("x","a")):
            assert run(lower,valid,args)==(2,b"")
        for exe,data,args in ((source,good,()),(lower,valid,("x",))):
            with open("/dev/full","wb") as fd:
                assert sp.run([str(exe),*args],input=data,stdout=fd).returncode==1
        # Verify exact u64 result throughout D1 + packer and actual exit status.
        for value in (0,1,42,255,256,MASK,0x123456789abcdef0):
            code,wire=check_source(SOURCE+f"var a: u64={value};yield a+0; }}".encode(),value)
            for target in (b"x",b"a"):
                code,old=check_wire(wire,target)
                assert code==0
                code,payload=run(direct,old)
                assert code==0
                code,image=run(pack,target+payload)
                assert code==0
                app=materialize(output/f"typed-{target.decode()}-{value}",image)
                if target==b"x":
                    assert run(app)==(value&255,b"")
        # Full binder driver: no hosted compiler in its execution path.
        example=ROOT/"examples/typed42.nir"
        driver=ROOT/"frontend/typed/compile.sh"
        for target in ("x","a"):
            app=output/f"typed-binder-{target}"
            cmd=["sh",str(driver),target,str(seed),str(example),str(app)]
            sp.run(cmd,check=True)
            data=app.read_bytes()
            sp.run(cmd,check=True)
            assert app.read_bytes()==data
            bad=tmp/"bad.nir";bad.write_bytes(SOURCE+b"yield unknown; }")
            assert sp.run(["sh",str(driver),target,str(seed),str(bad),str(app)]).returncode==2
            assert app.read_bytes()==data
            if target=="x":
                assert run(app)==(42,b"")
        print(nsource,"source oracle cases;",nwire,"wire oracle cases; x64 execution and cross-target generation passed")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--execute-arm",action="store_true")
    args=ap.parse_args()
    if args.execute_arm:
        apps=list(args.output.glob("typed-a-*"))
        assert len(apps)==7
        for app in apps:
            app.chmod(0o755)
            assert run(app.resolve())==(int(app.name.rsplit("-",1)[1])&255,b"")
        app=args.output/"typed-binder-a"
        app.chmod(0o755)
        assert run(app.resolve())==(42,b"")
        print("8 native ARM64 programs passed (including binder)")
    else:
        build(args.output.resolve())
if __name__=="__main__":
    main()
