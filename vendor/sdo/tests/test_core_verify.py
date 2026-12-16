"""Independent finite causal certificate oracle and native checker tests."""
import hashlib
from pathlib import Path
import random
import struct
import subprocess as sp
import tempfile

from test_g1d import ROOT, G, execute, materialize, hex_image, run

MAX = (1 << 64) - 1
CHECK = ROOT / "core/verify/x86_64-linux"


def words(*v):
    return struct.pack("<" + "Q" * len(v), *v)


def certificate(budget, regions, events):
    return (words(budget, len(regions), len(events))
            + b"".join(words(*r) for r in regions)
            + b"".join(words(*e) for e in events))


def reference(budget, regions, events):
    """Set-based independent checker of the restricted abstract semantics."""
    if len(regions) > 64 or len(events) > 64:
        return 3
    prev_end = 0
    for start, size in regions:
        if not size or start < prev_end:
            return 2
        prev_end = start + size
        if prev_end > budget or prev_end > MAX:
            return 3
    ancestors = []
    histories = [[] for _ in regions]
    active = set()
    for i, (mask, op, region, offset, size) in enumerate(events):
        if mask >> i:
            return 2
        parents = {p for p in range(i) if mask & (1 << p)}
        reach = set(parents)
        for p in parents:
            reach.update(ancestors[p])
        ancestors.append(reach)
        if op == 0:
            if region or offset or size:
                return 2
            continue
        if op not in (1, 2, 3) or region >= len(regions):
            return 2
        if any(prior not in reach for prior in histories[region]):
            return 2
        if op == 1:
            if region in active or offset or size:
                return 2
            active.add(region)
        elif op == 2:
            if region not in active or not size or offset + size > regions[region][1]:
                return 2
        elif op == 3:
            if region not in active or offset or size:
                return 2
            active.remove(region)
        histories[region].append(i)
    return 2 if active else 0


def acquire(mask, r):
    return (mask, 1, r, 0, 0)


def access(mask, r, off, size):
    return (mask, 2, r, off, size)


def release(mask, r):
    return (mask, 3, r, 0, 0)


def join(mask):
    return (mask, 0, 0, 0, 0)


def permute(events, rng):
    """Produce a random topological witness for the same event DAG."""
    remaining = set(range(len(events)))
    mapping, result = {}, []
    while remaining:
        ready = [i for i in sorted(remaining)
                 if all(p in mapping for p in range(i) if events[i][0] & (1 << p))]
        i = rng.choice(ready)
        mask, *fields = events[i]
        remapped = sum(1 << mapping[p] for p in range(i) if mask & (1 << p))
        mapping[i] = len(result)
        result.append((remapped, *fields))
        remaining.remove(i)
    return result


def main():
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        seed = materialize(folder/"seed", hex_image(G/"seed/x86_64-linux.hex"))
        nas0 = materialize(folder/"nas0", execute(seed, (G/"assembler/x86_64-linux.hex").read_bytes()))
        expected = execute(seed, CHECK.with_suffix(".hex").read_bytes())
        assert len(expected) == 706
        assert hashlib.sha256(expected).hexdigest() == "295ef702074d2a67222ed53d771a02617ca9c71afae16ed2aedbd1b2a5e8c87e"
        actual = execute(nas0, CHECK.with_suffix(".nas0").read_bytes())
        assert actual == expected
        obj, raw = folder/"audit.o", folder/"audit"
        sp.run(["as", "--64", "-o", str(obj), str(CHECK.with_suffix(".S"))], check=True)
        sp.run(["objcopy", "-O", "binary", "-j", ".text", str(obj), str(raw)], check=True)
        assert raw.read_bytes() == actual
        checker = materialize(folder/"verify", actual)

        def check(budget, regions, events, status=None):
            want = reference(budget, regions, events)
            if status is not None:
                assert want == status
            got = run(checker, certificate(budget, regions, events))
            assert got == (want, b""), (budget, regions, events, want, got)

        regs = [(0, 8), (8, 8)]
        valid = [acquire(0, 0), acquire(0, 1), access(1, 0, 0, 8),
                 access(2, 1, 0, 8), join(12), release(16, 0), release(16, 1)]
        check(16, regs, valid, 0)
        check(0, [], [], 0)
        check(16, regs, [], 0)
        check(8, [(0, 8)], [acquire(0, 0), release(1, 0), acquire(2, 0), release(4, 0)], 0)
        check(8, [(0, 8)], [acquire(0, 0)] + [join(1 << i) for i in range(62)]
              + [release(1 << 62, 0)], 0)
        check(64, [(i, 1) for i in range(64)], [join(0)]*64, 0)
        check(MAX, [(0, MAX)], [acquire(0, 0), access(1, 0, MAX-1, 1), release(2, 0)], 0)
        for regions, events, status in (
            ([(0, 8), (7, 8)], [], 2),
            ([(0, 0)], [], 2),
            ([(MAX, 1)], [], 3),
            ([(0, 17)], [], 3),
            (regs, [acquire(1, 0)], 2),
            (regs, [join(2)], 2),
            (regs, [acquire(0, 2)], 2),
            (regs, [access(0, 0, 0, 1)], 2),
            (regs, [release(0, 0)], 2),
            (regs, [acquire(0, 0)], 2),
            (regs, [acquire(0, 0), acquire(1, 0)], 2),
            (regs, [acquire(0, 0), access(0, 0, 0, 8), release(2, 0)], 2),
            (regs, [acquire(0, 0), access(1, 0, 7, 2), release(2, 0)], 2),
            (regs, [acquire(0, 0), access(1, 0, MAX, 2)], 2),
            (regs, [acquire(0, 0), access(1, 0, 0, 0)], 2),
            (regs, [acquire(0, 0), release(1, 0), acquire(0, 0)], 2),
            (regs, [acquire(0, 0), release(1, 0), release(2, 0)], 2),
            (regs, [acquire(0, 0), release(1, 0), access(2, 0, 0, 1)], 2),
            (regs, [(0, 0, 1, 0, 0)], 2),
            (regs, [(0, 4, 0, 0, 0)], 2),
            (regs, [(0, 1, 0, 1, 0)], 2),
            ([(i, 1) for i in range(65)], [], 3),
            (regs, [join(0)]*65, 3),
        ):
            check(16, regions, events, status)
        good = certificate(16, regs, valid)
        for end in range(len(good)):
            assert run(checker, good[:end]) == (2, b""), end
        assert run(checker, good + b"\0") == (2, b"")
        assert run(checker, words(MAX, MAX, 0)) == (3, b"")
        rng = random.Random(20261130)
        for _ in range(100):
            check(16, regs, permute(valid, rng), 0)
        # Random arbitrary inputs exercise malformed/state/causality checks.
        for _ in range(300):
            events = [(rng.randrange(1 << min(i+1, 10)), rng.randrange(5),
                       rng.randrange(3), rng.randrange(10), rng.randrange(10))
                      for i in range(rng.randrange(12))]
            check(16, regs, events)
        # Generate longer valid chains for independent disjoint regions,
        # then permute and mutate them; reference decides each mutation.
        for _ in range(100):
            events = []
            for r in range(4):
                events.append(acquire(0, r))
                for _ in range(rng.randrange(1, 8)):
                    off = rng.randrange(8)
                    events.append(access(1 << (len(events)-1), r, off, rng.randrange(1, 9-off)))
                events.append(release(1 << (len(events)-1), r))
            regions = [(8*r, 8) for r in range(4)]
            events = permute(events, rng)
            check(32, regions, events, 0)
            i = rng.randrange(len(events))
            e = list(events[i])
            k = rng.randrange(5)
            e[k] = rng.randrange(16)
            events[i] = tuple(e)
            check(32, regions, events)
    print("Core V0: native bootstrap, audit, 600 randomized/permuted certificates, bounds and rejection passed")


if __name__ == "__main__":
    main()
