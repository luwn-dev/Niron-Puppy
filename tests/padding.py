"""Apache-2.0. Developer experiment on trusted native-core.sh outputs only.
Keep the bootstrap free of post-processors. Measure the potential benefit
of generating smaller ELF files by checking each next stage independently.
"""
from pathlib import Path
import struct
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def compact(path):
    data = path.read_bytes()
    if data[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<Q', data, 32)[0] != 64:
        raise ValueError(path)
    if struct.unpack_from('<HH', data, 54) != (56, 2):
        raise ValueError('expected two program headers')
    rx, rw = (struct.unpack_from('<II6Q', data, off) for off in (64, 120))
    if (rx[:4] != (1, 5, 0, 0x400000) or rx[5] != rx[6] or rw[:2] != (1, 6)
            or rw[3] != 0x600000 or rw[7] != 4096 or rw[5] > rw[6]
            or rw[2] != (rx[5] if rw[5] else 0) or rx[5] + rw[5] != len(data)):
        raise ValueError('unexpected bootstrap ELF layout')
    # Preserve the virtual addresses and memory sizes. Linux supplies zeros.
    out = bytearray(data[:rx[5]].rstrip(b'\0'))
    if len(out) < 176:
        raise ValueError('empty code')
    struct.pack_into('<Q', out, 64 + 32, len(out))
    if rw[5]:
        init = data[rw[2]:].rstrip(b'\0')
        out.extend(bytes(-len(out) % rw[7]))
        struct.pack_into('<Q', out, 120 + 8, len(out))
        struct.pack_into('<Q', out, 120 + 32, len(init))
        out.extend(init)
    print(path.name, len(data), '->', len(out))
    return out


def check(d, tmp):
    for name, src, expected in [('rung', ROOT/'bootstrap/pilot.rung', 'pilot'),
                                ('pilot', d/'core.c', 'core-a'),
                                ('core-a', d/'core.c', 'core-b')]:
        exe = tmp/name
        exe.write_bytes(compact(d/name))
        exe.chmod(0o700)
        if name == 'core-a':
            dst = tmp/'rebuilt'
            sp.run([exe, '-o', dst, src], check=True, timeout=60)
            output = dst.read_bytes()
        else:
            output = sp.check_output([exe], input=src.read_bytes(), timeout=60)
        if output != (d/expected).read_bytes():
            raise SystemExit('mismatch rebuilding ' + expected)
    print('All three next-stage images reproduced')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as work:
        check(Path(sys.argv[1]).resolve(), Path(work))
