"""Apache-2.0. Developer comparison, piped bytes, checked outputs, shuffled medians."""
from pathlib import Path
import random
import statistics
import struct
import subprocess as sp
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendor/genesis'
sys.path.insert(0, str(GEN / 'tests'))
from test_fusion_producer import fixture
from test_fusion_producer_indexed import indexed

rng = random.Random(901)


def measure(name, variants, n, expected):
    samples = {k: [] for k in variants}
    keys = list(variants)
    for i in range(n + 1):
        rng.shuffle(keys)
        for k in keys:
            start = time.perf_counter_ns()
            value = variants[k]()
            dt = time.perf_counter_ns() - start
            if value != expected:
                raise ValueError((name, k, len(value), len(expected)))
            if i:
                samples[k].append(dt / 1e6)
    print(name, n, *(f'{k}={statistics.median(v):.4f}' for k, v in samples.items()), flush=True)


def bench(tmp):
    def tool(path):
        src = GEN / path / 'x86_64-linux.hex'
        if path == 'trial':
            src = ROOT / 'bootstrap/g0.hex'
        exe = tmp / path.replace('/', '-')
        exe.write_bytes(bytes.fromhex(src.read_text()))
        exe.chmod(0o700)
        return exe

    def pipe(exe, data, *args):
        return sp.check_output([exe, *args], input=data, timeout=30)

    seeds = [tool('genesis/'+v) for v in ('seed', 'seed/experimental', 'fast', 'simd')]
    profiles = dict(zip(['250', '242', 'Fast', 'SIMD', '220'], seeds + [tool('trial')]))
    raw = rng.randbytes(128 * 1024)
    for name, source, out in [
        ('NAS-HEX', (GEN / 'unified/x86_64-linux.hex').read_bytes(), tool('unified').read_bytes()),
        ('dense', raw.hex().encode(), raw), ('spaced', raw.hex(' ').encode(), raw),
        ('comments', b''.join(raw[i:i+16].hex(' ').encode()+b' # data\n'
                               for i in range(0, len(raw), 16)), raw)]:
        print('input', len(source), 'output', len(out))
        measure(name, {k: lambda p=p: pipe(p, source) for k, p in profiles.items()}, 9, out)
    for name, data in [('dense-large', raw.hex().encode()*16),
                       ('spaced-large', raw.hex(' ').encode()*16)]:
        measure(name, {k: lambda p=p: pipe(p, data) for k, p in profiles.items()
                       if k in ['Fast', 'SIMD']}, 15, raw*16)
    tools = {k: tool(p) for k, p in [('Unified', 'unified'), ('F1-C', 'fused/compact'),
                                     ('F2', 'fused/sparse'), ('U0', 'fusion/direct')]}
    parts = ['nas3', 'nas2', 'nas1', 'assembler']
    chain = [tool('genesis/'+p) for p in parts]
    old = [tool('archive/optimized/'+p) for p in parts]

    def four(stages, data):
        for exe in stages:
            data = pipe(exe, data)
        return data

    for name, src in [('Rung', (ROOT/'bootstrap/rung.nas3').read_bytes()),
                      ('memory42', (GEN/'examples/memory42-x64.nas3').read_bytes()),
                      ('HEX', b'00 '*21845), ('mnemonics', b'ret '*16384),
                      ('mixed', b'x64.movi:r0,000000000000002a x64.st:r0,r4,00000000 x64.add:r0,r1\n'*512),
                      ('jumps', b':a '+b'jmp:a '*8192),
                      ('AArch64', b':a '+b'00 00 00 00 a64.b:a '*1500)]:
        group = {k: lambda p=p: pipe(p, src, 'a') for k,p in tools.items()}
        group.update(split=lambda: four(chain, src), archived=lambda: four(old, src))
        measure(name, group, 41, four(chain, src))
    u1 = tool('fusion/typed')
    n = 1400
    source = b'x64.add:r0,r1 '*n
    binary = struct.pack('<8sQQ', b'NIRONU1', 3*n, 1) + struct.pack('<BBBBIQ', 4,0,1,0,0,0)*n
    result = pipe(tools['Unified'], source, 'a')
    measure('add-only', {'Unified': lambda: pipe(tools['Unified'], source, 'a'),
                         'U1': lambda: pipe(u1, binary)}, 41, result)

    p0, p1, p2 = (tool('fusion/producer'+v) for v in ('', '/indexed', '/sort'))

    def resolve(exe, src):
        with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out:
            inp.write(src)
            inp.seek(0)
            sp.run([exe], stdin=inp, stdout=out, check=True, timeout=30)
            out.seek(0)
            return out.read()

    for n in (8, 128, 512, 1024):
        ids = list(range(n))
        rng.shuffle(ids)
        data, answer = fixture([(bytes(8*n), 1, [(8*i, f's{j}') for i,j in enumerate(ids)],
                                 [(8*i, f's{i}', 0) for i in range(n)])])
        sorted_data = indexed(data)[0]
        measure(f'names-{n}', {'P0':lambda:resolve(p0,data), 'P1':lambda:resolve(p1,sorted_data),
                               'P2+P1':lambda:resolve(p1,resolve(p2,data))}, 7, answer)


with tempfile.TemporaryDirectory() as work:
    bench(Path(work))
