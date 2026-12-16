"""Independent packed data and closed R0 oracle; native tools have no Python dependency."""
import argparse
import hashlib
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, CR, TARGETS, execute, materialize, hex_image, run, verify_image
from test_crystal_direct import request, evaluate, execute_u64, MASK
from test_crystal_direct_reg import cases

TOOLS = {
    "core/packed": (518, "bb2fefc1491b9b3e133dad44534a2e61e39d231670f158ac6796a0323b5beaab"),
    "crystal/fold": (481, "65f26a405348003994d77f9b606d17b2fbb97e2dd14a87a1973a7d35c4bfbd24"),
}


def words(*v):
    return struct.pack("<" + "Q"*len(v), *v)


def packed_request(kind, param, values, budget):
    return kind + words(param,len(values),budget,*values)


def test_packed(tool):
    rng = random.Random(2026)
    for n in (1,2,3,7,8,9,255,256,257,2**32+1,2**63+1,MASK):
        width = (n-1).bit_length()
        values = [rng.randrange(n) for _ in range(101)]
        size = (width*len(values)+7)//8
        data = sum(v << (width*i) for i,v in enumerate(values)).to_bytes(size,"little")
        assert execute(tool,packed_request(b"i",n,values,size)) == data
        if size:
            assert run(tool,packed_request(b"i",n,values,size-1)) == (3,b"")
        assert run(tool,packed_request(b"i",n,[n],8)) == (2,b"")
    for width in range(1,65):
        values = [rng.getrandbits(width) for _ in range(17)]
        size = (width*len(values)+7)//8
        data = sum(v << (width*i) for i,v in enumerate(values)).to_bytes(size,"little")
        assert execute(tool,packed_request(b"b",width,values,size)) == data
        if width<64:
            assert run(tool,packed_request(b"b",width,[1<<width],8)) == (2,b"")
    assert execute(tool,packed_request(b"i",3,[0,2,1],1)) == b"\x18"
    assert execute(tool,packed_request(b"i",1,[0]*100,0)) == b""
    assert execute(tool,packed_request(b"b",3,[],0)) == b""
    for inp,status in (
        (b"",2),(b"i"+words(0,0,0),2),(b"b"+words(65,0,0),2),
        (b"b"+words(0,0,0),2),(b"q"+words(1,0,0),2),
        (b"b"+words(64,MASK, MASK),3),
        (packed_request(b"i",3,[1],1)[:-1],2),
        (packed_request(b"i",3,[1],1)+b"x",2),
        (packed_request(b"i",256,[1,256],2),2),
    ):
        assert run(tool,inp)[0] == status
    print("T0: all 64 bits widths, index boundaries, packed data, overflow and metadata erasure passed")


def test_fold(tool,d1):
    for target in (b"x",b"a"):
        for seq in cases():
            expected = evaluate(seq)
            output = execute(tool,request(target,0,seq))
            assert output == request(target,0,[expected])
            code = execute(d1,output)
            assert code == execute(d1,request(target,0,[expected]))
            if target == b"x":
                assert execute_u64(code) == expected
        for bad in (b"",request(target,0,[]),request(target,0,[(2,)]),
                    request(target,0,[1,2]),request(target,0,[1])[:-1],
                    request(target,0,[1])+b"x",target+words(0)+b"\xff"):
            assert run(tool,bad)==(2,b"")
        seq = [1]*8192+[(2,)]*8191
        assert execute(tool,request(target,0,seq))==request(target,0,[8192])
        assert run(tool,request(target,0,[1]*8193+[(2,)]*8192))==(3,b"")
    assert run(tool,request(b"?",0,[1]))==(2,b"")
    print("R0: 510 differential programs, stack boundary and malformed input passed")


def build(output):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)
        seed=materialize(folder/"seed",hex_image(G/"seed/x86_64-linux.hex"))
        nas0=materialize(folder/"nas0",execute(seed,(G/"assembler/x86_64-linux.hex").read_bytes()))
        native={}
        for directory,(size,digest) in TOOLS.items():
            src=ROOT/directory/"x86_64-linux"
            expected=execute(seed,src.with_suffix(".hex").read_bytes())
            assert len(expected)==size and hashlib.sha256(expected).hexdigest()==digest
            assert execute(nas0,src.with_suffix(".nas0").read_bytes())==expected
            sp.run(["as","--64","-o",str(folder/"audit.o"),str(src.with_suffix(".S"))],check=True)
            sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
            assert (folder/"audit").read_bytes()==expected
            native[directory]=materialize(folder/src.parent.name,expected)
        pack,fold=native["core/packed"],native["crystal/fold"]
        d1=materialize(folder/"d1",execute(seed,(ROOT/"crystal/direct_reg/x86_64-linux.hex").read_bytes()))
        test_packed(pack)
        test_fold(fold,d1)
        flat=materialize(folder/"flat",execute(seed,(CR/"x86_64-linux.hex").read_bytes()))
        static=materialize(folder/"static",execute(seed,(ROOT/"crystal/static/x86_64-linux.hex").read_bytes()))
        from test_g1d_static import manifest, layout
        packed=execute(pack,packed_request(b"i",3,[0,2,1],1))
        for target,(mode,arch,name) in TARGETS.items():
            isa=b"a" if arch=="a64" else b"x"
            payload=execute(d1,execute(fold,request(isa,0,[19,23,(2,)])))
            assert payload==bytes.fromhex("b82a000000c3" if isa==b"x" else "400580d2c0035fd6")
            image=execute(flat,mode+payload)
            verify_image(target,image,payload)
            path=materialize(output/name.replace("return42","fold42"),image)
            if mode==b"x":
                assert run(path)==(42,b"")
            # Trusted machine-code fixture: extract second packed index and add 40.
            # Not a general safe indexed-load lowering yet.
            if mode==b"a":
                src=folder/"packed.S"
                obj=folder/"packed.o"
                src.write_text(".text\nldrb w0,[x0]\nubfx w0,w0,#2,#2\nadd w0,w0,#40\nret\n")
                sp.run(["clang","--target=aarch64-linux-gnu","-c",str(src),"-o",str(obj)],check=True)
                from test_g1c import elf_text
                payload=elf_text(obj)
            else:
                payload=bytes.fromhex(("0fb607" if mode==b"x" else "0fb601")+"c1e80283e00383c028c3")
            image=execute(static,manifest(mode,payload,packed,b"",1))
            offsets,_=layout(mode,image,len(payload),1,0,1)
            assert image[offsets[1]:offsets[1]+1]==b"\x18"
            path=materialize(output/name.replace("return42","packed42"),image)
            if mode==b"x":
                assert run(path)==(42,b"")
    print("T0/R0: native bootstrap, audit and cross-target generation passed")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--execute",choices=TARGETS)
    args=parser.parse_args()
    if args.execute:
        for stem in ("fold42","packed42"):
            path=args.output/TARGETS[args.execute][2].replace("return42",stem)
            path.chmod(0o755)
            assert run(path)==(42,b"")
        print(args.execute,"folded and packed-data programs returned 42")
    else:
        build(args.output)


if __name__=="__main__":
    main()
