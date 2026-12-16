"""Static image writer: bootstrap, permissions, relocations and native execution."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, TARGETS, execute, materialize, hex_image, run, u32, u64

STATIC = ROOT / "crystal/static"


def manifest(mode, code, ro, data, bss, records=()):
    return (struct.pack("<cHHHHH", mode, len(code), len(ro), len(data), bss, len(records))
            + code + ro + data
            + b"".join(struct.pack("<BBHHH", *r) for r in records))


def layout(mode, data, code_size, ro_size, init_size, bss):
    if mode != b"w":
        stub = 20 if mode == b"a" else 34
        assert data[:6] == b"\x7fELF\x02\x01"
        assert struct.unpack_from("<H", data, 18)[0] == (183 if mode == b"a" else 62)
        assert u64(data, 24) == 0x4000e8
        assert struct.unpack_from("<H", data, 56)[0] == 3
        assert [u32(data, 64+i*56+4) for i in range(3)] == [5, 4, 6]
        assert u64(data, 96) == u64(data, 104) == 232 + stub + code_size
        assert u64(data, 152) == u64(data, 160) == ro_size
        assert u64(data, 208) == init_size and u64(data, 216) == init_size + bss
        assert [u64(data, 64+i*56+48) for i in range(3)] == [65536]*3
        sh = u64(data, 40)
        assert struct.unpack_from("<HHH", data, 58) == (64, 6, 5)
        names = data[u64(data, sh+320+24):]
        assert names == b"\0.text\0.rodata\0.data\0.bss\0.shstrtab\0"
        assert [u32(data, sh+i*64+4) for i in range(1,6)] == [1,1,1,8,3]
        assert [u64(data, sh+i*64+8) for i in range(1,5)] == [6,2,3,3]
        assert [u64(data, sh+i*64+32) for i in range(1,5)] == [stub+code_size,ro_size,init_size,bss]
        assert u64(data, sh+256+16) == 0x420000 + init_size
        return (232+stub, 0x10000, 0x20000), (0x4000e8+stub, 0x410000, 0x420000)
    assert data[:2] == b"MZ" and data[0x80:0x84] == b"PE\0\0"
    assert struct.unpack_from("<HH", data, 0x84) == (0x8664,4)
    assert u32(data, 0xd0) == 0x5000
    assert u32(data, 0xd4) == 1024
    section = 0x188
    assert [data[section+i*40:section+i*40+8].rstrip(b"\0") for i in range(4)] == [b".text",b".rdata",b".data",b".idata"]
    assert [u32(data,section+i*40+12) for i in range(4)] == [0x1000,0x2000,0x3000,0x4000]
    assert [u32(data,section+i*40+36) >> 29 for i in range(4)] == [3,2,6,6]
    assert u32(data,0x190) == code_size+39
    assert u32(data,0x1b8) == ro_size
    assert u32(data,0x1e0) == init_size+bss
    raw = (init_size+511)&-512
    assert u32(data,0x1e8) == raw
    assert u32(data,0x1ec) == (0x2400 if raw else 0)
    imports = u32(data,0x214)
    assert imports == 0x2400+raw and len(data) == imports+512
    assert data[imports+72:imports+85] == b"KERNEL32.dll\0"
    assert data[imports+88:imports+100] == b"ExitProcess\0"
    assert not any(data[0x2400+init_size:imports])
    return (1024+39, 0x1400, 0x2400), (0x140001000+39,0x140002000,0x140003000)


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        seed = materialize(folder/"seed", hex_image(G/"seed/x86_64-linux.hex"))
        nas0, nas1, nas2, nas3 = [
            materialize(folder/name, execute(seed, (G/sub/"x86_64-linux.hex").read_bytes()))
            for name,sub in zip(("nas0","nas1","nas2","nas3"),("assembler","nas1","nas2","nas3"))
        ]

        def assemble(source):
            return execute(nas0, execute(nas1, execute(nas2, execute(nas3, source))))

        expected = execute(seed, (STATIC/"x86_64-linux.hex").read_bytes())
        assert len(expected) == 3548
        assert hashlib.sha256(expected).hexdigest() == "84ac553deed5ba141ba7f209406ca4359a41fd373864f16da4a7165c401384f3"
        actual = assemble((STATIC/"x86_64-linux.nas2").read_bytes())
        assert actual == expected
        packer = materialize(folder/"static-pack", actual)
        sp.run(["as","--64","-o",str(folder/"audit.o"),str(STATIC/"x86_64-linux.S")],check=True)
        sp.run(["objcopy","-O","binary","-j",".text",str(folder/"audit.o"),str(folder/"audit")],check=True)
        assert (folder/"audit").read_bytes() == actual
        for target,(mode,arch,name) in TARGETS.items():
            source = ROOT/"examples"/f"static42-{'win64' if mode==b'w' else arch}.nas3"
            code = assemble(source.read_bytes())
            ro = struct.pack("<Q",19)
            data = struct.pack("<QQ",0,23)
            inp = manifest(mode,code,ro,data,8,[(2,1,0,0,0)])
            image = execute(packer,inp)
            assert image == execute(packer,inp)
            offsets,vas = layout(mode,image,len(code),len(ro),len(data),8)
            assert image[offsets[0]:offsets[0]+len(code)] == code
            assert image[offsets[1]:offsets[1]+len(ro)] == ro
            assert u64(image,offsets[2]) == vas[1]
            assert u64(image,offsets[2]+8) == 23
            path = materialize(output/name.replace("return42","static42"),image)
            if mode==b"x":
                assert run(path) == (42,b"")
            # Exercise all 9 source/target section pairs without executing dummy code.
            recs = [(src,dst,dst*8,1,0) for src in range(3) for dst in range(3)]
            image = execute(packer,manifest(mode,b"\0"*32,b"\0"*32,b"\0"*32,8,recs))
            offsets,vas = layout(mode,image,32,32,32,8)
            for src,dst,off,to,_ in recs:
                assert u64(image,offsets[src]+off) == vas[dst]+to
            # Target a zero-filled byte, but source must be initialized.
            image = execute(packer,manifest(mode,b"\0"*8,b"\0"*8,b"\0"*8,8,[(1,2,0,15,0)]))
            offsets,vas = layout(mode,image,8,8,8,8)
            assert u64(image,offsets[1]) == vas[2]+15
            # BSS-only region (native Linux execution tested below).
            image = execute(packer,manifest(mode,b"\0"*8,b"\0",b"",8))
            layout(mode,image,8,1,0,8)
            # Exact maximum sizes, maximum record count and final target byte.
            records = [(0,2,i*8,4095,0) for i in range(256)]
            image = execute(packer,manifest(mode,b"\0"*4000,b"\0"*4096,b"\0"*4096,0,records))
            offsets,vas = layout(mode,image,4000,4096,4096,0)
            assert u64(image,offsets[0]+255*8) == vas[2]+4095

        good = manifest(b"x",b"\0"*16,b"\0"*16,b"\0"*16,8)
        bad = [
            (b"",2),(good[:-1],2),(good+b"\0",2),
            (manifest(b"q",b"\0"*8,b"\0",b"",8),2),
            (manifest(b"a",b"\0",b"\0",b"",8),2),
            (manifest(b"x",b"",b"\0",b"",8),2),
            (manifest(b"x",b"\0",b"",b"",8),2),
            (manifest(b"x",b"\0",b"\0",b"",0),2),
            (manifest(b"x",b"\0"*4001,b"\0",b"",8),3),
            (manifest(b"x",b"\0",b"\0"*4097,b"",8),3),
            (manifest(b"x",b"\0",b"\0",b"\0"*4096,1),3),
            (manifest(b"x",b"\0"*8,b"\0",b"",8,[(0,1,0,0,0)]*257),3),
        ]
        for records in (
            [(3,1,0,0,0)],[(2,3,0,0,0)],[(2,1,9,0,0)],[(2,1,0,16,0)],
            [(2,1,0,0,1)],[(2,1,0,0,0),(2,1,7,0,0)],
            [(2,1,8,0,0),(2,1,0,0,0)],[(2,1,16,0,0)],[(2,2,0,24,0)],
        ):
            bad.append((manifest(b"x",b"\0"*16,b"\0"*16,b"\0"*16,8,records),2))
        for inp,status in bad:
            assert run(packer,inp) == (status,b""),(len(inp),status)
        # Real zero-filled memory, including the no-initialized-data case.
        for target,(mode,arch,name) in TARGETS.items():
            code = bytes.fromhex({"x":"488b06c3","w":"488b02c3","a":"200040f9c0035fd6"}[mode.decode()])
            image = execute(packer,manifest(mode,code,b"\0",b"",8))
            path = materialize(output/name.replace("return42","bss0"),image)
            if mode==b"x":
                assert run(path) == (0,b"")
        # OS actually enforces read-only mapping and non-executable writable memory.
        for code in (bytes.fromhex("48c70701000000c3"),bytes.fromhex("ffe6")):
            image = execute(packer,manifest(b"x",code,b"\0"*8,b"\xc3",8))
            path = materialize(folder/"protection",image)
            assert run(path)[0] == -11
    print("G1d.5: native bootstrap, audit, section permissions, ABS64, bounds and static execution passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    build(parser.parse_args().output)
