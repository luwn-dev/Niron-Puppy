"""Independent oracles for the native streaming layout planner and ELF writer."""
import argparse
import hashlib
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, execute, materialize, hex_image, run

MAX = (1 << 64) - 1
FORMATS = {
    "layout": (327, "d3627c3d808179eabe959d93fdd66acb26edee5255d32132a5a238b7514a0c37"),
    "stream_elf": (1396, "9ffdc49f4be6af89fe927fbb9e25bcaf684ae93bff374c6b717eb6f2416b2462"),
}


def words(*v):
    return struct.pack("<" + "Q" * len(v), *v)


def aligned(n, a):
    return (n + a - 1) & -a


def bootstrap(folder):
    seed = materialize(folder/"seed", hex_image(G/"seed/x86_64-linux.hex"))
    nas0 = materialize(folder/"nas0", execute(seed, (G/"assembler/x86_64-linux.hex").read_bytes()))
    tools = {}
    for name, (size, digest) in FORMATS.items():
        src = ROOT/"crystal"/name/"x86_64-linux"
        expected = execute(seed, src.with_suffix(".hex").read_bytes())
        assert len(expected) == size and hashlib.sha256(expected).hexdigest() == digest
        actual = execute(nas0, src.with_suffix(".nas0").read_bytes())
        assert actual == expected
        obj, raw = folder/"audit.o", folder/"audit.bin"
        sp.run(["as", "--64", "-o", str(obj), str(src.with_suffix(".S"))], check=True)
        sp.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(raw)], check=True)
        assert raw.read_bytes() == actual
        tools[name] = materialize(folder/name, actual)
    return tools


def test_layout(tool):
    rng = random.Random(2026)
    records = [(rng.randrange(2000), 1 << rng.randrange(17)) for _ in range(150000)]
    offsets, cursor = [], 0
    for size, alignment in records:
        cursor = aligned(cursor, alignment)
        offsets.append(cursor)
        cursor += size
    request = words(cursor) + b"".join(words(*r) for r in records)
    assert execute(tool, request) == words(*offsets, cursor)
    assert execute(tool, words(0)) == words(0)
    assert execute(tool, words(MAX, MAX, 1)) == words(0, MAX)
    assert execute(tool, words(1 << 63, 1, 1, 0, 1 << 63)) == words(0, 1 << 63, 1 << 63)
    for data, status in (
        (b"", 2), (b"\0"*7, 2), (words(0)+b"\0", 2),
        (words(8, 1, 0), 2), (words(8, 1, 3), 2),
        (words(8, 9, 1), 3), (words(MAX, MAX, 1, 1, 1), 3),
        (words(MAX, MAX, 1, 0, 2), 3),
    ):
        assert run(tool, data)[0] == status
    # Independent status and exact provisional output oracle.
    def reference(data):
        if len(data)<8:
            return 2,b""
        budget=int.from_bytes(data[:8],"little")
        cursor=0
        out=bytearray()
        for pos in range(8,len(data),16):
            if len(data)-pos<16:
                return 2,bytes(out)
            size,a=struct.unpack_from("<QQ",data,pos)
            if not a or a&(a-1):
                return 2,bytes(out)
            if cursor+a-1>MAX:
                return 3,bytes(out)
            offset=aligned(cursor,a)
            cursor=offset+size
            if cursor>min(MAX,budget):
                return 3,bytes(out)
            out.extend(words(offset))
        return 0,bytes(out)+words(cursor)

    rng=random.Random(42)
    cases=[b"",words(0),words(MAX)]
    for _ in range(2000):
        budget=rng.choice([MAX,0,4096,rng.getrandbits(64)])
        data=words(budget)+b"".join(words(
            rng.choice([0,1,16,MAX,rng.getrandbits(64),rng.randrange(500)]),
            rng.choice([0,3,1<<rng.randrange(64),rng.getrandbits(64)]))
            for _ in range(rng.randrange(12)))
        cases.append(data)
        if rng.randrange(2):
            cases.append(data[:rng.randrange(len(data))])
    for data in cases:
        assert run(tool,data)==reference(data)
    with open("/dev/full","wb") as full:
        assert sp.run([str(tool)],input=words(0),stdout=full).returncode==1
    print("layout: 150000 records, 3010 differential cases, real write failure and overflow passed")


def request(mode, budget, code, ro, data, bss):
    return words(mode, budget, len(code), len(ro), len(data), bss) + code + ro + data


def check_elf(image, mode, code, ro, data, bss):
    page, stub = (4096,34) if mode == 120 else (65536,40)
    assert image[:6] == b"\x7fELF\x02\x01"
    assert struct.unpack_from("<H", image, 18)[0] == (62 if mode == 120 else 183)
    assert struct.unpack_from("<Q", image, 24)[0] == 0x400120
    assert struct.unpack_from("<H", image, 56)[0] == 4
    headers = [struct.unpack_from("<II6Q", image, 64+i*56) for i in range(4)]
    end = 288+stub+len(code)
    ro_off = aligned(end,page)
    data_off = aligned(ro_off+len(ro),page)
    assert headers == [
        (1,5,0,0x400000,0x400000,end,end,page),
        (1,4,ro_off,0x400000+ro_off,0x400000+ro_off,len(ro),len(ro),page),
        (1,6,data_off,0x400000+data_off,0x400000+data_off,len(data),len(data)+bss,page),
        (0x6474e551,6,0,0,0,0,0,16),
    ]
    assert image[288+stub:end] == code
    assert image[ro_off:ro_off+len(ro)] == ro
    assert image[data_off:] == data
    assert not any(image[end:ro_off])
    assert not any(image[ro_off+len(ro):data_off])
    if mode == 120:
        assert struct.unpack_from("<Q",image,290)[0] == 0x400000+ro_off
        assert struct.unpack_from("<Q",image,300)[0] == 0x400000+data_off
    else:
        assert struct.unpack_from("<QQ",image,312) == (0x400000+ro_off,0x400000+data_off)
    return aligned(data_off+len(data)+bss,page)


def test_elf(tool, output):
    budget = 64 << 20
    bss = 16 << 20
    for mode, name, raw, nop in (
        (120,"x86_64-linux","488b0748030648894608488b4608c3",b"\x90"),
        (97,"aarch64-linux","020040f9230040f94000038b200400f9200440f9c0035fd6",bytes.fromhex("1f2003d5")),
    ):
        for repeats in (0, 16384, 100000):
            code = bytes.fromhex(raw) + nop*repeats
            ro = words(19) + bytes(repeats)
            data = words(23)
            req = request(mode,budget,code,ro,data,bss)
            image = execute(tool,req)
            minimum = check_elf(image,mode,code,ro,data,bss)
            assert execute(tool, request(mode,minimum,code,ro,data,bss)) == image
            assert run(tool, request(mode,minimum-1,code,ro,data,bss)) == (3,b"")
            path = materialize(output/("stream42-"+name),image)
            if mode == 120:
                assert run(path) == (42,b"")
        for bad,status in (
            (req[:-1],2),(req+b"\0",2),(req[:47],2),
            (words(mode,budget,MAX-3,8,8,8),3),
            (words(mode,budget,4,8,MAX,1),3),
            (words(mode,budget,4,0,8,8),2),
            (words(0,budget,4,8,8,8),2),
        ):
            actual = run(tool,bad)[0]
            assert actual == status, (mode, len(bad), actual, status)
        # A genuine BSS-only region should start zero-filled.
        zero = bytes.fromhex("488b06c3" if mode == 120 else "200040f9c0035fd6")
        image = execute(tool,request(mode,budget,zero,b"\0",b"",8192))
        check_elf(image,mode,zero,b"\0",b"",8192)
        path = materialize(output/("stream0-"+name),image)
        if mode == 120:
            assert run(path) == (0,b"")
    assert run(tool,words(97,budget,1,1,1,1)) == (2,b"")
    print("stream ELF: dynamic sections, 64-bit sizes, exact budget, BSS and NX stack passed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--execute-arm",action="store_true")
    args = parser.parse_args()
    if args.execute_arm:
        for stem,status in (("stream42",42),("stream0",0)):
            path = args.output/(stem+"-aarch64-linux")
            path.chmod(0o755)
            assert run(path) == (status,b"")
        print("AArch64: native streaming ELF examples executed")
        return
    args.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        tools = bootstrap(Path(temp))
        test_layout(tools["layout"])
        test_elf(tools["stream_elf"],args.output)


if __name__ == "__main__":
    main()
