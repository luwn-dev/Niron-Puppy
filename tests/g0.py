"""Apache-2.0. Developer test of the strict seed contract, independent of Puppy."""
from pathlib import Path
import argparse
import random
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendor/genesis/genesis'


def reference(data):
    comment = False
    pending = None
    out = bytearray()
    for c in data:
        if c == 10:
            comment = False
        elif c == 35:
            comment = True
        elif comment or c in b' \t\v\f\r':
            continue
        elif c in b'0123456789abcdefABCDEF':
            digit = int(chr(c), 16)
            if pending is None:
                pending = digit
            else:
                out.append(16 * pending + digit)
                pending = None
        else:
            return 2, bytes(out)
    return (0 if pending is None else 2), bytes(out)


def cases(full):
    for prefix in [b'', b'A', b'#', b'8#', b'00 ']:
        for c in range(256):
            yield prefix + bytes([c])
    if full:
        # Empty / each pending high digit, in and out of a comment.
        # The suffix probes comment state before LF and pending value after LF.
        for n in range(17):
            for mark in [b'', b'#']:
                head = (b'' if n == 16 else ('%x' % n).encode()) + mark
                yield head
                for c in range(256):
                    yield head + bytes([c]) + b'c\n0f'
    rng = random.Random(901)
    for _ in range(1000 if full else 100):
        yield bytes(rng.choices(b'0123456789abcdefABCDEF# \t\n\v\f\r!z', k=rng.randrange(150)))
    yield bytes(range(256)).hex().encode()
    yield b'#' + bytes([255]) * 65537 + b'\n01'
    yield b'a# split pair\nF ' * 513
    for boundary in (16, 4096, 8192):
        for delta in (-1, 0, 1):
            for tail in (b'a3', b'Z', b' #note\n55', b'F#open'):
                yield b'3' * (boundary + delta) + tail


def audit(base, prefix, work, full, toolprefix):
    src = base.with_suffix('.S')
    exe = work / 'image'
    obj = work / 'audit.o'
    sp.run([toolprefix+'as', '-o', obj, src], check=True)
    sp.run([toolprefix+'objcopy', '-O', 'binary', '-j', '.text', obj, exe], check=True)
    exercise(base, prefix, exe, full)


def exercise(base, prefix, exe, full):
    encoded = base.with_suffix('.hex').read_bytes()
    exe.chmod(0o700)
    raw = exe.read_bytes()
    if raw != bytes.fromhex(encoded.decode()):
        raise SystemExit(f'assembly disagrees with HEX at {base}')
    cmd = prefix + [str(exe)]
    for total, data in enumerate(cases(full), 1):
        p = sp.run(cmd, input=data, capture_output=True, timeout=10)
        if (p.returncode, p.stdout) != reference(data):
            raise SystemExit(f'{base}: {data[:60]!r} status={p.returncode} out={p.stdout[:32]!r}')
    if sp.check_output(cmd, input=encoded, timeout=10) != raw:
        raise SystemExit('self reproduction failed')
    with open('/dev/full', 'wb') as sink:
        if sp.run(cmd, input=b'ff', stdout=sink, timeout=10).returncode != 1:
            raise SystemExit('write status')
    with open('/dev/null', 'wb') as invalid_fd:
        if sp.run(cmd, stdin=invalid_fd, capture_output=True, timeout=10).returncode != 1:
            raise SystemExit('read status')
    print(base.relative_to(ROOT), len(raw), total, 'cases + self and I/O passed', flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    target = cli.add_mutually_exclusive_group()
    target.add_argument('--native-arm', action='store_true')
    target.add_argument('--arm', help='path to qemu-aarch64')
    cli.add_argument('--cross', default='aarch64-linux-gnu-')
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        if args.arm or args.native_arm:
            audit(ROOT/'bootstrap/g0-arm64', [] if args.native_arm else [args.arm],
                  Path(tmp), args.native_arm, '' if args.native_arm else args.cross)
            for d in ('seed', 'seed/experimental'):
                audit(GEN/d/'aarch64-linux', [] if args.native_arm else [args.arm],
                      Path(tmp), args.native_arm, '' if args.native_arm else args.cross)
        else:
            for d in ('seed', 'seed/experimental', 'fast', 'simd'):
                audit(GEN/d/'x86_64-linux', [], Path(tmp), True, '')
            audit(ROOT/'bootstrap/g0', [], Path(tmp), True, '')
