"""Compact NAS candidates: exact differential regression and independent ISA oracles."""
from pathlib import Path
import random
import subprocess as sp
import tempfile

from test_g1c import ROOT, execute, materialize, run, verify_encodings
from test_g1d_memory import verify_encodings as verify_memory

DIRS = ("assembler", "nas1", "nas2", "nas3")
SIZES = (805, 1335, 1382, 1179)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        seed = materialize(folder/"seed", bytes.fromhex(
            (ROOT/"genesis/seed/x86_64-linux.hex").read_text()))
        old, new = [], []
        for i, directory in enumerate(DIRS):
            original = ROOT/"genesis"/directory/"x86_64-linux"
            compact = ROOT/"archive/optimized"/directory/"x86_64-linux"
            a = execute(seed, original.with_suffix(".hex").read_bytes())
            b = execute(seed, compact.with_suffix(".hex").read_bytes())
            assert len(b) == SIZES[i] and len(b) < len(a)
            old.append(materialize(folder/f"old{i}", a))
            new.append(materialize(folder/f"new{i}", b))
            sp.run(["as","--64","-o",str(folder/"audit.o"),str(compact.with_suffix(".S"))],check=True)
            sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
            assert (folder/"audit").read_bytes() == b, (directory, "independent assembly")
        cases = 0

        def compare(i, data):
            nonlocal cases
            a, b = run(old[i],data), run(new[i],data)
            assert a == b, (i,data[:80],a[0],b[0],a[1][:32],b[1][:32])
            cases += 1
            return b

        for i,directory in enumerate(DIRS):
            source=(ROOT/"archive/optimized"/directory/"x86_64-linux.nas0").read_bytes()
            expected=new[i].read_bytes()
            assert compare(0,source)==(0,expected)
            # Numeric labels -> names, then feed through all applicable stages.
            import re
            named=re.sub(rb"@([0-9a-f]{2})\b",rb":L\1",source)
            named=re.sub(rb"([!%])([0-9a-f]{2})\b",rb"\1L\2",named)
            data=named if i else source
            for _ in range(3):
                result=data
                for j in range(i,-1,-1):
                    result=execute(new[j],result)
                assert result==expected,(i,"native reproduction")
            original=(ROOT/"genesis"/directory/f"x86_64-linux.nas{i}").read_bytes()
            for j in range(i,-1,-1):
                status,original=compare(j,original)
                assert status==0
            assert original==old[i].read_bytes()
            for data in (b"",b" "*65536,b" "*65537,b"# comment\n",b"\0",b"\xff",b"00# comment\n"):
                compare(i,data)
            for path in (old[i],new[i]):
                with open("/dev/full","wb") as full:
                    assert sp.run([str(path)],input=b"00",stdout=full,timeout=15).returncode==1
                def closed_stdin():
                    import os
                    os.close(0)
                assert sp.run([str(path)],capture_output=True,preexec_fn=closed_stdin,timeout=15).returncode==1

        # Exhaustive byte classification at the changed parser positions.
        for value in range(256):
            c=bytes([value])
            for data in (c+b"0",b"0"+c,b"@"+c+b"0",b"@00 "+c+b"00"):
                compare(0,data)
            for data in (c+b"0",b"0"+c,b":"+c+b"abc",b":a"+c):
                compare(1,data)
            for data in (b"x64.movi:r15,"+c+b"0"*15,
                         b"a64.movi:x30,0"+c+b"00",
                         b"a64.addi:x0,x1,0"+c+b"0"):
                compare(2,data)
            for data in (b"x64.ld:r15,r12,"+c+b"0"*7,
                         b"a64.ld:x30,sp,0"+c+b"00",
                         b"a64.spadd:0"+c+b"0"):
                compare(3,data)

        for data in (b"@01"+b"%01"*16384,b"@01"+b"%01"*16385,
                     b"@00 "+b"G01"*16383+b"@01 G00",
                     b"@01 "+b"00 "*127+b"!01",
                     b"!01 "+b"00 "*128+b"@01",b"@01 @01",b"%ff",
                     b"@00 ^01 00000000 @01 ~00",b"00 ^00 @00"):
            compare(0,data)
        for data in (b" ".join(b":n%d"%i for i in range(256)),
                     b" ".join(b":n%d"%i for i in range(257)),
                     b"a64.ret "*5461,b"a64.ret "*5462,b"jmp:future :future ret",
                     b":Foo :foo %Foo %foo",b":" + b"x"*31,b":" + b"x"*32):
            compare(1,data)
        rng=random.Random(826)
        for _ in range(250):
            programs=[
                b"@00 "+b" ".join(rng.choice((b"00",b"ff",b"%00",b"&00")) for _ in range(32)),
                b":start "+b" ".join(rng.choice((b"nop",b"ret",b"jmp:start",b"a64.b.eq:start")) for _ in range(32)),
                " ".join(f"x64.{rng.choice(('mov','add','sub','xor','and','or','cmp'))}:r{rng.randrange(16)},r{rng.randrange(16)}" for _ in range(32)).encode(),
                " ".join(f"x64.{rng.choice(('ld','st'))}:r{rng.randrange(16)},r{rng.randrange(16)},{rng.getrandbits(32):08x}" for _ in range(32)).encode()
            ]
            for i,data in enumerate(programs):
                compare(i,data)
                p=rng.randrange(len(data))
                compare(i,data[:p]+bytes([rng.randrange(256)])+data[p+1:])
        for arch in ("x64","a64"):
            verify_encodings(new[2],folder,arch)
            verify_memory(new[3],folder,arch)
        # Native short/near branches and conditional opcodes through all stages.
        for example in (ROOT/"examples").glob("*.nas*"):
            ext=example.suffix
            i=int(ext[-1])
            if not 0<=i<=3:
                continue
            data=example.read_bytes()
            for j in range(i,-1,-1):
                status,data=compare(j,data)
                assert status==0
        print("Compact NAS:",cases,"exact differential cases, I/O errors, 3 generations, GNU/Clang oracles passed",flush=True)


if __name__=="__main__":
    main()
