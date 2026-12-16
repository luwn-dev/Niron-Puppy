"""Keep historical images independent of the current production chain."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile
from test_seed import ROOT, reference
from test_g1c import materialize, run

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for name,size,digest in (("minimal-331",331,"83917d4fecf93de7c5447109fa97bdb5e4a667e40a4804dbe175bd662f5a3cb7"),
                            ("minimal-255",255,"76be95247b43717457d453c18d6b5219c34839a42556da9349988a85a557ec61"),
                            ("fast-344",344,"691939faf18833f64be719de055b71a7fa07e9b0a85dc36423417e1ae48fcfd6")):
            src=ROOT/"archive/history"/name/"x86_64-linux"
            raw=bytes.fromhex(src.with_suffix(".hex").read_text())
            assert len(raw)==size and hashlib.sha256(raw).hexdigest()==digest
            sp.run(["as","--64","-o",str(folder/"a.o"),str(src.with_suffix(".S"))],check=True)
            sp.run(["objcopy","-O","binary","-j",".text",str(folder/"a.o"),str(folder/"audit")],check=True)
            assert (folder/"audit").read_bytes()==raw
            path=materialize(folder/"seed",raw)
            for i in range(256):
                for prefix in (b"",b"0",b"#",b"01 ",b"0 # hi\n"):
                    data=prefix+bytes([i])
                    assert run(path,data)==reference(data)
            assert run(path,raw.hex().encode())==(0,raw)
    print("Historical seeds: hashes, audits, grammar and reproduction passed")

if __name__=="__main__":
    main()
