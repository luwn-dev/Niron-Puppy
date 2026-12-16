"""V3: native reproduction, independent ownership oracle and whole-arena execution."""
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

V3 = ROOT / "core/checked_domains/x86_64-linux"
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
    end = 0
    for offset, n, w in domains:
        if not n or not 1 <= w <= 64 or offset < end:
            return 2
        if n*w > MAX:
            return 3
        end = offset + (n*w+7)//8
        if end > budget:
            return 3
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
        expected = execute(seed, V3.with_suffix(".hex").read_bytes())
        assert len(expected) == 1302
        assert hashlib.sha256(expected).hexdigest() == "1c6f2d4b8af581cc873981a9f1c930cebdb9c2ceb26716342bab21f54bb697b3"
        assert execute(nas0, V3.with_suffix(".nas0").read_bytes()) == expected
        sp.run(["as", "--64", "-o", str(folder/"audit.o"), str(V3.with_suffix(".S"))], check=True)
        sp.run(["objcopy", "-O", "binary", "-j", ".text", str(folder/"audit.o"), str(folder/"audit")], check=True)
        assert (folder/"audit").read_bytes() == expected
        tool = materialize(folder/"v3", expected)
        rng = random.Random(42)
        for w in range(1, 65):
            for _ in range(20):
                n = rng.randrange(1, 30)
                extent = (n*w+7)//8
                ds = [(0,n,w),(extent+2,n,w)]
                budget = 2*extent+4
                i,j = rng.randrange(n),rng.randrange(n)
                v,u = rng.getrandbits(w),rng.getrandbits(w)
                e = [(0,3,1,0,0,0),(0,3,2,0,0,0),(1,2,1,1,i,v),
                     (4,1,1,1,i,0),(2,2,2,2,j,u),(8,4,1,0,0,0),
                     (16,4,2,0,0,0)]
                data = rng.randbytes(budget)
                check_value(tool,budget,ds,e,data)
                # Same independent domains, interleave write before read instead.
                swapped = [e[0],e[1],e[2],e[4],e[3],
                           (16,4,1,0,0,0),(8,4,2,0,0,0)]
                check_value(tool,budget,ds,swapped,data)
                # Random mutations are checked by a separate state/reachability oracle.
                bad = list(e)
                k = rng.randrange(len(bad))
                rec = list(bad[k])
                rec[rng.randrange(6)] = rng.randrange(10)
                bad[k] = tuple(rec)
                want = reference(budget,ds,bad)
                status,code = run(tool,encode(budget,ds,bad))
                assert status == want, (ds,bad,want,status)
                if want == 0:
                    check_value(tool,budget,ds,bad,data)
                else:
                    assert code == b""
        ds = [(0,3,6),(3,3,6)]
        e = [(0,3,1,0,0,0),(1,2,1,1,1,42),(2,1,1,1,1,0),(4,4,1,0,0,0)]
        good = encode(6,ds,e)
        code = check_value(tool,6,ds,e,b"\0"*6)
        for i in range(len(good)):
            assert run(tool,good[:i]) == (2,b"")
        assert run(tool,good+b"x") == (2,b"")
        for i,rec in [(0,(0,4,1,0,0,0)),(1,(0,2,1,1,1,42)),
                      (1,(1,2,1,2,1,42)),(1,(1,2,1,1,3,42)),
                      (1,(1,2,1,1,1,64)),(2,(2,1,1,1,1,1)),
                      (3,(4,3,1,0,0,0))]:
            bad = list(e)
            bad[i] = rec
            assert run(tool,encode(6,ds,bad)) == (2,b"")
        for budget,domains,events in [
            (6,ds,e[:-1]), (6,[(0,3,6),(2,3,6)],e), (5,ds,e),
            (4097,ds,e), (4096,[(0,MAX,2)],e),
            (6,[],e), (6,ds,[]), (6,ds,[(0,0,0,0,0,0)]*65),
            (65,[(i,1,1) for i in range(65)],e),
        ]:
            want = reference(budget,domains,events)
            assert run(tool,encode(budget,domains,events)) == (want,b"")
        chain = [(0,3,1,0,0,0),(1,4,1,0,0,0),(2,3,1,0,0,0),(4,1,1,1,0,0)]
        chain += [(1<<(i-1),0,0,0,0,0) for i in range(4,63)]
        chain += [(1<<62,4,1,0,0,0)]
        check_value(tool,1,[(0,1,1)],chain,b"\1")
        # Last byte of maximum arena and highest domain ID.
        check_value(tool,4096,[(i,1,1) for i in range(63)]+[(4095,1,1)],
                    [(0,3,64,0,0,0),(1,2,64,64,0,1),(2,1,64,64,0,0),(4,4,64,0,0,0)],b"\0"*4096)
        # Native ELF fixture. Binding arena to extent is explicit, test-only.
        static = materialize(folder/"static",execute(seed,(ROOT/"crystal/static/x86_64-linux.hex").read_bytes()))
        app = materialize(folder/"app",execute(static,manifest(b"x",code,b"\0",b"\0"*6,0)))
        assert run(app) == (42,b"")
    print("V3: bootstrap, audit, 2560 full arena executions, 1280 mutations, ownership and ELF passed")


if __name__ == "__main__":
    main()
