"""Independent U1 encoding oracle and cross-host native tests."""
import argparse
import hashlib
import pathlib
import random
import struct
import subprocess as sp
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
TYPED = ROOT / "fusion/typed"


def head(target, budget):
    return struct.pack("<8sQQ", b"NIRONU1\0", budget, target)


def row(op, dst=0, src=0, count=0, payload=0, reserved=0):
    return struct.pack("<BBBBIQ", op, dst, src, count, reserved, payload)


def oracle(target, op, dst=0, src=0, count=0, payload=0):
    if op == 0:
        return payload.to_bytes(8, "little")[:count]
    if target == 1:
        if op == 1:
            return b"\xc3"
        if op == 2:
            return b"\x90"
        if op == 10:
            return bytes((0x48 | (dst >> 3), 0xb8 | (dst & 7))) + struct.pack("<Q", payload)
        codes = {3:0x89,4:0x01,5:0x29,6:0x31,7:0x21,8:0x09,9:0x39}
        return bytes((0x48 | ((src >> 3) << 2) | (dst >> 3),
                      codes[op], 0xc0 | ((src & 7) << 3) | (dst & 7)))
    if op == 1:
        return struct.pack("<I", 0xd65f03c0)
    if op == 2:
        return struct.pack("<I", 0xd503201f)
    if op == 10:
        return b"".join(struct.pack("<I", (0xd2800000 if i == 0 else 0xf2800000) |
                                    (i << 21) | (((payload >> (16*i)) & 65535) << 5) | dst)
                        for i in range(4))
    if op == 3:
        return struct.pack("<I", 0xaa0003e0 | src << 16 | dst)
    if op == 9:
        return struct.pack("<I", 0xeb00001f | src << 16 | dst << 5)
    codes = {4:0x8b000000,5:0xcb000000,6:0xca000000,7:0x8a000000,8:0xaa000000}
    return struct.pack("<I", codes[op] | src << 16 | dst << 5 | dst)


def invoke(exe, data):
    p = sp.run([str(exe)], input=data, capture_output=True, timeout=60)
    return p.returncode, p.stdout


def verify(exe):
    rng = random.Random(971)
    cases = 0

    def check(data, status, expected):
        nonlocal cases
        actual = invoke(exe, data)
        assert actual == (status, expected), (data[:56], actual[0], status, actual[1][:32], expected[:32])
        cases += 1

    for target, n in ((1,16),(2,31)):
        records = []
        expected = []
        # Every legal pair for each register opcode.
        for op in range(3,10):
            for dst in range(n):
                for src in range(n):
                    records.append(row(op,dst,src))
                    expected.append(oracle(target,op,dst,src))
        for dst in range(n):
            for value in (0,1,0xffff,0x10000,0x123456789abcdef0,2**64-1,rng.getrandbits(64)):
                records.append(row(10,dst,payload=value))
                expected.append(oracle(target,10,dst,payload=value))
        for op in (1,2):
            records.append(row(op))
            expected.append(oracle(target,op))
        for size in range(1,9):
            value = rng.getrandbits(size*8)
            records.append(row(0,count=size,payload=value))
            expected.append(oracle(target,0,count=size,payload=value))
        data, raw = b"".join(records), b"".join(expected)
        check(head(target,len(raw))+data,0,raw)
        check(head(target,len(raw)-1)+data,3,raw[:-len(expected[-1])])
        check(head(target,0),0,b"")
        check(head(target,0)+row(1),3,b"")
        check(head(target,1<<20)+row(0,count=8,payload=0x0102030405060708)*131072,
              0,b"\x08\x07\x06\x05\x04\x03\x02\x01"*131072)
        first = oracle(target,1)
        for bad in (row(11),row(3,n,0),row(3,0,n),row(4,payload=1),
                    row(2,dst=1),row(1,payload=1),row(10,src=1),
                    row(10,count=1),row(0,count=0),row(0,count=9),
                    row(0,count=1,payload=256),row(0,dst=1,count=1),
                    row(0,src=1,count=1),row(1,reserved=1),row(3,count=1)):
            check(head(target,100)+row(1)+bad,2,first)
        for i in range(1,16):
            check(head(target,100)+row(1)+row(2)[:i],2,first)
        for i in range(24):
            check(head(target,100)[:i],2,b"")
    check(head(0,100),2,b"")
    check(head(3,100),2,b"")
    check(b"badmagic"+head(1,100)[8:],2,b"")
    print("U1 native cases",cases,"including exhaustive register pairs and 1 MiB output",flush=True)


def audit(out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        win_source = tmp/"windows.S"
        win_source.write_bytes(sp.check_output(["python3",str(TYPED/"generate_windows.py")]))
        for target, source in (("x86_64-linux",TYPED/"x86_64-linux.S"),
                               ("x86_64-windows",win_source)):
            obj, raw = tmp/"audit.o", out/target
            sp.run(["as","--64","-I",str(TYPED),"-o",str(obj),str(source)],check=True)
            assert not sp.check_output(["nm","-u",str(obj)]).strip()
            sp.run(["objcopy","-O","binary","-j",".text",str(obj),str(raw)],check=True)
            image = raw.read_bytes()
            canonical = TYPED/(target+".hex")
            if canonical.exists():
                assert bytes.fromhex(canonical.read_text()) == image
            print("U1_IMAGE",target,len(image),hashlib.sha256(image).hexdigest(),flush=True)
            for i in range(0,len(image),32):
                print("U1HEX",target,image[i:i+32].hex(" "),flush=True)
        compact_source = tmp/"compact.S"
        compact_source.write_bytes(sp.check_output(["python3",str(TYPED/"generate_windows.py"),"--compact"]))
        compact = out/"x86_64-windows-compact"
        sp.run(["as","--64","-I",str(TYPED),"-o",str(tmp/"audit.o"),str(compact_source)],check=True)
        assert not sp.check_output(["nm","-u",str(tmp/"audit.o")]).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(tmp/"audit.o"),str(compact)],check=True)
        old = (out/"x86_64-windows").read_bytes()
        new = compact.read_bytes()
        assert len(new)==2048 and len(old)==5120
        assert bytes.fromhex((TYPED/"experimental/x86_64-windows.hex").read_text()) == new
        assert hashlib.sha256(new).hexdigest()=="f8cdb68e6035ec770cc45fa443739a3ef1bdd695cd8b287d8df725a560f75c56"
        # Exactly three header bytes change; executable and imported bytes
        # are identical at unchanged RVAs, with no executable RW mapping.
        assert [i for i in range(512) if old[i]!=new[i]]==[0x9d,0x199,0x1c5]
        assert old[0x200:0x600]==new[0x200:0x600]
        assert old[0x600:0x1200]==bytes(0xc00)
        assert old[0x1200:]==new[0x600:]
        print("U1 compact PE: 2048 B, exact code/import bytes and RVAs")
        elf=out/"x86_64-linux"
        elf.chmod(0o700)
        verify(elf)
        seed=tmp/"g0"
        seed.write_bytes(bytes.fromhex((ROOT/"genesis/seed/x86_64-linux.hex").read_text()))
        seed.chmod(0o700)
        for image in (elf,out/"x86_64-windows",compact):
            data=image.read_bytes()
            assert invoke(seed,data.hex().encode())==(0,data)
        (out/"seed.hex").write_text((ROOT/"genesis/seed/x86_64-windows.hex").read_text())


def windows(out):
    with tempfile.TemporaryDirectory() as tmp:
        tmp=pathlib.Path(tmp)
        seed=tmp/"g0.exe"
        seed.write_bytes(bytes.fromhex((out/"seed.hex").read_text()))
        for name in ("x86_64-windows","x86_64-windows-compact"):
            image=(out/name).read_bytes()
            assert invoke(seed,image.hex().encode())==(0,image)
            exe=tmp/"u1.exe"
            exe.write_bytes(image)
            verify(exe)



def native_arm():
    with tempfile.TemporaryDirectory() as tmp:
        tmp=pathlib.Path(tmp)
        obj, elf = tmp/"audit.o", tmp/"u1"
        sp.run(["as","-o",str(obj),str(TYPED/"aarch64-linux.S")],check=True)
        assert not sp.check_output(["nm","-u",str(obj)]).strip()
        sp.run(["objcopy","-O","binary","-j",".text",str(obj),str(elf)],check=True)
        elf.chmod(0o700)
        image=elf.read_bytes()
        canonical=TYPED/"aarch64-linux.hex"
        if canonical.exists():
            assert bytes.fromhex(canonical.read_text())==image
        print("U1_IMAGE aarch64-linux",len(image),hashlib.sha256(image).hexdigest(),flush=True)
        for i in range(0,len(image),32):
            print("U1HEX aarch64-linux",image[i:i+32].hex(" "),flush=True)
        seed=tmp/"g0"
        seed.write_bytes(bytes.fromhex((ROOT/"genesis/seed/aarch64-linux.hex").read_text()))
        seed.chmod(0o700)
        assert invoke(seed,image.hex().encode())==(0,image)
        verify(elf)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("build","windows","arm"))
    p.add_argument("folder",type=pathlib.Path)
    a=p.parse_args()
    if a.mode=="arm":
        native_arm()
    else:
        (audit if a.mode=="build" else windows)(a.folder)

