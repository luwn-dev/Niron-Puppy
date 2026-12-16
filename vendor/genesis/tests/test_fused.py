"""Unified NAS composition and stage-wise exact comparison."""
from pathlib import Path
import random
import subprocess as sp
import tempfile
import statistics
import time
from test_g1c import ROOT, materialize

def run(path, data, mode=None):
    p=sp.run([str(path)]+([mode] if mode is not None else []),input=data,capture_output=True,timeout=15)
    return p.returncode,p.stdout

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        src=ROOT/"archive/f1/x86_64-linux"
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(src.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert not sp.check_output(["nm","-u",str(folder/"audit.o")],text=True).strip()
        binary=(folder/"audit").read_bytes()
        assert len(binary)==3659
        seed=materialize(folder/"seed",bytes.fromhex(
            (ROOT/"genesis/seed/x86_64-linux.hex").read_text()))
        assert run(seed,src.with_suffix(".hex").read_bytes())==(0,binary)
        assert bytes.fromhex(src.with_suffix(".hex").read_text())==binary
        tool=materialize(folder/"fused",binary)
        for i in range(3):
            assert run(tool,src.with_suffix(".nas0").read_bytes(),"0")==(0,binary)
            tool=materialize(folder/f"rebuilt{i}",binary)
        stages=[materialize(folder/f"nas{i}",bytes.fromhex(
            (ROOT/"archive/optimized"/d/"x86_64-linux.hex").read_text()))
            for i,d in enumerate(("assembler","nas1","nas2","nas3"))]
        for mode in ("", "4", "00", "A", "asm"):
            assert run(tool,b"",mode)==(2,b"")
        assert run(tool,b"")==(2,b"")
        # Independent ISA encoding oracles from the existing suite.
        import test_g1c
        import test_g1d_memory
        def adapter(mode):
            def checked(path,data):
                status,result=run(path,data,mode)
                assert status==0,(mode,data[:80],status)
                return result
            return checked
        test_g1c.execute=adapter("2")
        test_g1d_memory.execute=adapter("3")
        for arch in ("x64","a64"):
            test_g1c.verify_encodings(tool,folder,arch)
            test_g1d_memory.verify_encodings(tool,folder,arch)
        unified=materialize(folder/"unified",bytes.fromhex(
            (ROOT/"unified/x86_64-linux.hex").read_text()))
        def compose(data):
            for path in stages[::-1]:
                status,data=run(path,data)
                if status:
                    return status,b""
            return 0,data
        cases=0
        def compare(data):
            nonlocal cases
            for i,path in enumerate(stages):
                assert run(tool,data,str(i))==run(path,data),(i,data[:80])
            assert run(tool,data,"a")==compose(data)==run(unified,data,"a"),("composition",data[:80],run(tool,data,"a"),compose(data))
            cases+=1
        for data in (b"",b" "*65536,b" "*65537,b"@00 "+b"%00"*16384,
                     b"@00 "+b"%00"*16385,b":a jmp:a",b":a :a",b"jmp:missing",
                     b"x64.ld:r0,r4,00000000 "*2731,b"a64.ret "*5462,
                     b"# comment\n",b"00#comment\nret",b"a64.b.eq:end a64.nop :end"):
            compare(data)
        # Virtual output limits and boundary labels (65536 and 65537).
        for data in (b"ret "*21845,b"ret "*21846,b":a "+b"ret "*16382+b" jmp:a",
                     b":a :a "+b"x64.add:r0,r1 "*4000,
                     b"00 "*21845,b"00 "*21846,b":a jmp8:a",
                     b"a64.b:eq",b"a64.b.eq:end a64.nop :end"):
            compare(data)
        for path in (ROOT/"examples").glob("*.nas*"): 
            compare(path.read_bytes())
        rng=random.Random(826)
        for _ in range(500):
            data=b" ".join(rng.choices([b"00",b"FF",b"ret",b"nop",b":a",b"jmp:a",
                  b"x64.movi:r15,000000000000002a",b"x64.add:r0,r1",
                  b"a64.addi:x0,x1,001",b"x64.ld:r0,r4,00000000",b"a64.ld:x0,sp,0008"],k=rng.randrange(50)))
            compare(data)
            if data:
                p=rng.randrange(len(data))
                compare(data[:p]+bytes([rng.randrange(256)])+data[p+1:])
        for b in range(256):
            compare(b"00 "+bytes([b])+b"0")
        for mode in ("0","1","2","3","a"):
            with open("/dev/full","wb") as full:
                assert sp.run([str(tool),mode],input=b"00",stdout=full,timeout=15).returncode==1
        for n in (128,512):
            data=b"x64.movi:r0,000000000000002a x64.st:r0,r4,00000000 x64.add:r0,r1\n"*n+b"ret"
            expected=compose(data)
            for name,fn in (("chain",compose),("unified",lambda d:run(unified,d,"a")),("fused",lambda d:run(tool,d,"a"))):
                times=[]
                for _ in range(7):
                    start=time.perf_counter()
                    assert fn(data)==expected
                    times.append((time.perf_counter()-start)*1000)
                print("FUSED_BENCH",n,name,round(statistics.median(times),4),flush=True)
        print("FUSED_CASES",cases,flush=True)

if __name__=="__main__":
    main()
