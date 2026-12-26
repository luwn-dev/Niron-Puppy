"""Apache-2.0. Developer audit of pinned Linux x64 seeds and assemblers."""
import hashlib
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendor/genesis'


def check(ok, detail):
    if not ok:
        raise SystemExit(f'profile mismatch: {detail}')


def run(tool, data, *args, status=0):
    p = subprocess.run([tool, *args], input=data, capture_output=True, timeout=5)
    check(p.returncode == status, (tool, args, data[:32], p.returncode))
    return p.stdout


def image(name):
    return (GEN / (name + '/x86_64-linux.hex')).read_bytes()


def audit(tmp, g0):
    canonical = image('genesis/seed/experimental')
    check(g0.read_bytes() == bytes.fromhex(canonical.decode()), 'supplied G0')
    check(run(g0, canonical) == g0.read_bytes(), 'G0 self')

    def make(label, source, size):
        obj = tmp / label.replace('/', '-')
        payload = run(g0, source)
        check(len(payload) == size, label)
        obj.write_bytes(payload)
        obj.chmod(0o700)
        print(f'{label:18} {size:4}  {hashlib.sha256(payload).hexdigest()}')
        return obj

    exp = GEN / 'genesis/seed/experimental'
    dense = (exp / 'hex-lf-x86_64-linux.hex').read_bytes()
    nas = image('unified')
    compact = make('hex-lf', dense, 222)
    check(run(compact, dense) == compact.read_bytes(), '222 self')
    check(run(compact, b''.join(nas.split())) == run(g0, nas), 'dense NAS')
    for ch in range(256):
        c = bytes([ch])
        if c in b'0123456789abcdefABCDEF':
            check(run(compact, c+b'\nF') == bytes([int(c+b'F', 16)]), ch)
        else:
            check(run(compact, c, status=0 if ch == 10 else 2) == b'', ch)
    run(compact, b'0', status=2)
    for name, size in [('seed', 250), ('trial', 220), ('fast', 319), ('simd', 628)]:
        src = (ROOT / "bootstrap/g0.hex").read_bytes() if name == "trial" else image("genesis/" + name)
        tool = make(name, src, size)
        check(run(tool, src) == tool.read_bytes(), name)
        check(run(tool, nas) == run(g0, nas), name)
        if name in ("seed", "trial"):
            for ch in range(256):
                c = bytes([ch])
                for data in [c, b'0'+c, b'00'+c, b'#'+c+b'\n01', b'f'+c+b'0']:
                    p = subprocess.run([g0], input=data, capture_output=True, timeout=5)
                    check(run(tool, data, status=p.returncode) == p.stdout, data)

    unified = make('unified', nas, 3536)
    symbolic = (GEN / 'unified/x86_64-linux.nas0').read_bytes()
    check(run(unified, symbolic, '0') == unified.read_bytes(), 'NAS self')
    inputs = [(ROOT / 'bootstrap/rung.nas3').read_bytes(),
              (GEN / 'examples/memory42-x64.nas3').read_bytes()]
    for group, sizes in [('genesis', [827, 1344, 1443, 1213]),
                         ('archive/optimized', [805, 1335, 1382, 1179])]:
        stages = [make(name, image(group+'/'+name), size)
                  for name, size in zip(['assembler', 'nas1', 'nas2', 'nas3'], sizes)]
        for src in inputs:
            stream = src
            for i in [3, 2, 1, 0]:
                separate = run(stages[i], stream)
                check(run(unified, stream, str(i)) == separate, (group, i))
                stream = separate
            check(run(unified, src, 'a') == stream, group)
        print(f'{group} standalone total {sum(sizes)}')
    for name, size in [('fused/compact', 3636), ('fused/sparse', 3842),
                       ('fusion/direct', 3913)]:
        tool = make(name.split('/')[1], image(name), size)
        for src in inputs:
            check(run(tool, src, 'a') == run(unified, src, 'a'), name)
    typed = make('U1', image('fusion/typed'), 861)
    for target, code in [(1, b'\xc3'), (2, bytes.fromhex('c0035fd6'))]:
        request = struct.pack('<8sQQ', b'NIRONU1', len(code), target) + bytes([1])+bytes(15)
        check(run(typed, request) == code, ('U1 ret', target))
        run(typed, request[:-1], status=2)
    print('Profile checks passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        audit(Path(work), Path(sys.argv[1]).resolve())
