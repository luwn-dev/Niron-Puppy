"""Reproducible A0/A2 same-record benchmark, process startup included."""
import random
import statistics
import struct
import tempfile
import time
from pathlib import Path
from test_g1c import ROOT,materialize
from test_nice_adaptive import run
from test_nice_blocks import raw,req

def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        paths={}
        for name,src in (("A0","adaptive"),("A1","adaptive/decode"),
                         ("A2","adaptive/blocks"),("A2dec","adaptive/blocks/decode")):
            paths[name]=materialize(folder/name,bytes.fromhex(
                (ROOT/src/"x86_64-linux.hex").read_text()))
        rng=random.Random(826)
        for name,prob in (("raw",0),("random15",.15),("dense",1),("clustered",None)):
            rs=[(rng.randrange(256),rng.randrange(1,21) if
                 (rng.random()<prob if prob is not None else i//256%2) else 0)
                for i in range(21845)]
            d0=struct.pack("<9Q",len(rs),2**64-1,0,31,0,0,0,0,0)+raw(rs)
            d2=req(rs)
            status,f0=run(paths["A0"],d0)
            assert status==0
            status,f2=run(paths["A2"],d2)
            assert status==0 and len(f2)<=len(f0)
            assert run(paths["A1"],f0)==run(paths["A2dec"],f2)==(0,raw(rs))
            work=[("A0",d0,f0),("A2",d2,f2),("A1",f0,raw(rs)),("A2dec",f2,raw(rs))]
            samples={key:[] for key in paths}
            for _ in range(21):
                rng.shuffle(work)
                for key,data,want in work:
                    start=time.perf_counter_ns()
                    assert run(paths[key],data)==(0,want)
                    samples[key].append((time.perf_counter_ns()-start)/1e6)
            print(name,len(f0),len(f2),f2[0],
                  {key:round(statistics.median(v),5) for key,v in samples.items()},flush=True)

if __name__=="__main__":
    main()
