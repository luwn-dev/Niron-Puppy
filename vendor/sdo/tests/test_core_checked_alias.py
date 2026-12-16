"""V5: native reproduction, independent ownership oracle and whole-arena execution."""
import ctypes
import hashlib
import mmap
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, execute, materialize, hex_image, run
from test_g1d_static import manifest

V5 = ROOT / "core/checked_alias/x86_64-linux"
MAX = (1 << 64) - 1


def encode(budget, domains, events):
    return (struct.pack("<3Q", budget, len(domains), len(events))
            + b"".join(struct.pack("<3Q", *d) for d in domains)
            + b"".join(struct.pack("<6Q", *e) for e in events))


def reference(budget, domains, events):
    if budget > 4096:
        return 3
    if not domains or not events:
        return 2
    if len(domains) > 64 or len(events) > 64:
        return 3
    spans = []
    for offset, n, w in domains:
        if not n or not 1 <= w <= 64:
            return 2
        if n*w > MAX:
            return 3
        end = offset + (n*w+7)//8
        if end > budget:
            return 3
        spans.append((offset, end))
    ancestors = []
    histories = [[] for _ in domains]
    active = set()
    reads, size = 0, 1
    for j, (deps, op, d, typed, i, v) in enumerate(events):
        if deps >> j:
            return 2
        reach = {k for k in range(j) if deps >> k & 1}
        for k in list(reach):
            reach.update(ancestors[k])
        ancestors.append(reach)
        if op == 0:
            if d or typed or i or v:
                return 2
            continue
        if op not in (1, 2, 3, 4) or not 1 <= d <= len(domains):
            return 2
        if any(k not in reach for k in histories[d-1]):
            return 2
        histories[d-1].append(j)
        if op == 3:
            if d in active or typed or i or v:
                return 2
            lo, hi = spans[d-1]
            for k, (a, b) in enumerate(spans, 1):
                if k != d and max(a, lo) < min(b, hi):
                    if k in active or any(p not in reach for p in histories[k-1]):
                        return 2
            active.add(d)
        elif op == 4:
            if d not in active or typed or i or v:
                return 2
            active.remove(d)
        else:
            _, n, w = domains[d-1]
            if d not in active or typed != d or i >= n or v >= 1 << w:
                return 2
            if op == 1:
                if v or reads:
                    return 2
                reads += 1
                size += 19*w+2
            else:
                size += 7*w
            # Reserve final RET; only check it at EOF in native tool.
            if size > 4001:
                return 3
    if active or reads != 1:
        return 2
    return 3 if size > 4000 else 0


def check_value(tool, budget, domains, events, data):
    assert reference(budget, domains, events) == 0
    code = execute(tool, encode(budget, domains, events))
    val = int.from_bytes(data, "little")
    result = None
    for _, op, d, _, i, v in events:
        if op in (1, 2):
            offset, _, w = domains[d-1]
            start, mask = offset*8+i*w, (1 << w)-1
            if op == 1:
                result = val >> start & mask
            else:
                val = val & ~(mask << start) | v << start
    arr = ctypes.create_string_buffer(data)
    # Test-only executable mapping. Crystal Static uses RX/RW segments.
    with mmap.mmap(-1, len(code), prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC) as mem:
        mem.write(code)
        f = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p)(
            ctypes.addressof(ctypes.c_char.from_buffer(mem)))
        assert f(None, arr) == result
    assert arr.raw == val.to_bytes(budget, "little") + b"\0"
    return code


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        seed = materialize(folder/"seed", hex_image(G/"seed/x86_64-linux.hex"))
        nas0 = materialize(folder/"nas0", execute(seed, (G/"assembler/x86_64-linux.hex").read_bytes()))
        expected = execute(seed, V5.with_suffix(".hex").read_bytes())
        assert len(expected) == 1338
        assert hashlib.sha256(expected).hexdigest() == "d461db42593a39bc29fdc9166d9961341f91ca2a42862aa8718c9841af7f2f3e"
        assert execute(nas0, V5.with_suffix(".nas0").read_bytes()) == expected
        sp.run(["as", "--64", "-o", str(folder/"audit.o"), str(V5.with_suffix(".S"))], check=True)
        sp.run(["objcopy", "-O", "binary", "-j", ".text", str(folder/"audit.o"), str(folder/"audit")], check=True)
        assert (folder/"audit").read_bytes() == expected
        tool = materialize(folder/"v5", expected)
        v3 = materialize(folder/"v3", execute(seed, (ROOT/"core/checked_domains/x86_64-linux.hex").read_bytes()))
        rng = random.Random(42)

        def check(budget, domains, events, data):
            want = reference(budget, domains, events)
            actual, code = run(tool, encode(budget, domains, events))
            assert actual == want, (domains, events, actual, want)
            if want:
                assert not code
            else:
                check_value(tool, budget, domains, events, data)

        for w in range(1,65):
            for _ in range(20):
                n = rng.randrange(1,30)
                extent = (n*w+7)//8
                ds = [(0,n,w),(rng.randrange(3),n,w)]
                budget = extent+2
                data = rng.randbytes(budget)
                i,j = rng.randrange(n),rng.randrange(n)
                v,u = rng.getrandbits(w),rng.getrandbits(w)
                e = [(0,3,1,0,0,0),(1,2,1,1,i,v),(2,4,1,0,0,0),
                     (4,3,2,0,0,0),(8,2,2,2,j,u),(16,1,2,2,j,0),(32,4,2,0,0,0)]
                assert reference(budget,ds,e)==0
                check(budget,ds,e,data)
                for _ in range(2):
                    bad=e.copy()
                    k=rng.randrange(len(bad))
                    rec=list(bad[k])
                    rec[rng.randrange(6)]=rng.randrange(16)
                    bad[k]=tuple(rec)
                    check(budget,ds,bad,data)
                bad=e.copy()
                bad[3]=(0,3,2,0,0,0)
                check(budget,ds,bad,data)
                # Previous disjoint subset generates exactly the same code.
                disjoint=[(0,n,w),(extent,n,w)]
                req=encode(2*extent,disjoint,e)
                assert execute(tool,req)==execute(v3,req)

        for ds,e,want in (
            ([(0,8,1),(0,8,1)],[(0,3,1,0,0,0),(0,3,2,0,0,0),(1,4,1,0,0,0),(2,1,2,2,0,0),(8,4,2,0,0,0)],2),
            ([(0,8,1),(1,8,1)],[(0,3,1,0,0,0),(0,3,2,0,0,0),(1,4,1,0,0,0),(2,1,2,2,0,0),(8,4,2,0,0,0)],0),
            ([(0,8,1),(0,8,1)],[(0,3,1,0,0,0),(1,4,1,0,0,0),(2,0,0,0,0,0),(4,3,2,0,0,0),(8,1,2,2,0,0),(16,4,2,0,0,0)],0),
        ):
            assert reference(2,ds,e)==want
            check(2,ds,e,b"\xa5\0")
        # A second view observes initialized surviving bytes, not a new object.
        ds=[(0,1,8),(0,1,8)]
        e=[(0,3,1,0,0,0),(1,2,1,1,0,42),(2,4,1,0,0,0),
           (4,3,2,0,0,0),(8,1,2,2,0,0),(16,4,2,0,0,0)]
        good=encode(1,ds,e)
        code=check_value(tool,1,ds,e,b"\0")
        for i in range(len(good)):
            assert run(tool,good[:i])==(2,b"")
        assert run(tool,good+b"x")==(2,b"")
        static=materialize(folder/"static",execute(seed,(ROOT/"crystal/static/x86_64-linux.hex").read_bytes()))
        app=materialize(folder/"app",execute(static,manifest(b"x",code,b"\0",b"\0",0)))
        assert run(app)==(42,b"")
    print("V5: 5120 differential cases, 1280 disjoint byte-equivalence checks, native reproduction and ELF passed")


if __name__=="__main__":
    main()
