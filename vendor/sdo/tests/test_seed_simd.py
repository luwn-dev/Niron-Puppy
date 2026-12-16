"""Independent SIMD lane checks and native reproduction."""
import hashlib
from pathlib import Path
import random
import subprocess as sp
import tempfile
from test_seed import ROOT, images, reference
from test_g1c import execute, materialize, run

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        seed=materialize(folder/"seed",images()["x86_64-linux"])
        nas0=materialize(folder/"nas0",execute(seed,(ROOT/"genesis/assembler/x86_64-linux.hex").read_bytes()))
        src=ROOT/"genesis/simd/x86_64-linux"
        binary=execute(seed,src.with_suffix(".hex").read_bytes())
        assert len(binary)==628
        assert hashlib.sha256(binary).hexdigest()=="e93b5e10d53092f7f86b738cb2b6ad002aaaba4da916c7e921cdd5f351f963b3"
        assert execute(nas0,src.with_suffix(".nas0").read_bytes())==binary
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(src.with_suffix(".S"))],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes()==binary
        simd=materialize(folder/"simd",binary)
        for i in range(16):
            for b in range(256):
                data=b"01ABCDEF01234567"[:i]+bytes([b])+b"01ABCDEF01234567"[i+1:]+b"1234567890abcdef\nAB"
                assert run(simd,data)==reference(data),(i,b)
        rng=random.Random(42)
        for n in (0,1,7,8,15,16,17,4095,4096,4097,16384,1048576):
            raw=rng.randbytes(n)
            for data in (raw.hex().encode(),raw.hex().upper().encode(),b"0 # comment\n"+raw.hex().encode()+b"1",raw.hex(" ").encode()):
                assert run(simd,data)==reference(data)
        for path in (ROOT/"genesis").rglob("*.hex"):
            assert execute(simd,path.read_bytes())==execute(seed,path.read_bytes())
        with open("/dev/full","wb") as full:
            assert sp.run([str(simd)],input=b"12"*4096,stdout=full).returncode==1
    print("G0 SIMD: 4096 lane cases, mixed streams, native reproduction passed")

if __name__=="__main__":
    main()
