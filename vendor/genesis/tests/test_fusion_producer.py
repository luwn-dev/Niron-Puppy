"""Independent oracle, native reproduction and P0/L1/L0 composition."""
import hashlib
import pathlib
import random
import struct
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
U64 = (1 << 64) - 1


def pack(*values):
    return struct.pack('<' + 'Q' * len(values), *values)


def key(name):
    return name.encode('ascii').ljust(32, b'\0')


def fixture(modules, budget=1 << 24, base=0x400000):
    symbols = [s for _, _, ss, _ in modules for s in ss]
    relocs = [r for _, _, _, rr in modules for r in rr]
    header = pack(budget, base, len(modules), len(symbols), len(relocs))
    directory = b''.join(pack(len(data), align, len(ss), len(rr))
                         for data, align, ss, rr in modules)
    payload = b''.join(m[0] for m in modules)
    source = (b'NIRONP1\0' + header + directory +
              b''.join(pack(off) + key(name) for off, name in symbols) +
              b''.join(pack(off) + key(name) + pack(kind) for off, name, kind in relocs) + payload)
    ids = {name: i for i, (_, name) in enumerate(symbols)}
    expected = (b'NIRONM1\0' + header + directory +
                b''.join(pack(off) for off, _ in symbols) +
                b''.join(pack(off, ids.get(name, 0), kind) for off, name, kind in relocs) + payload)
    return source, expected


class ProducerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        folder = pathlib.Path(temp.name)

        def tool(name, path):
            exe = folder / name
            exe.write_bytes(bytes.fromhex((ROOT / path).read_text()))
            exe.chmod(0o700)
            return exe

        source = ROOT / 'fusion/producer/x86_64-linux'
        cls.producer = tool('p0', source.with_suffix('.hex'))
        cls.layout = tool('l1', 'fusion/modules/x86_64-linux.hex')
        cls.link = tool('l0', 'fusion/link/x86_64-linux.hex')
        seed = tool('g0', 'genesis/seed/x86_64-linux.hex')
        nas = tool('nas', 'unified/x86_64-linux.hex')
        image = cls.producer.read_bytes()
        assert len(image) == 952
        assert hashlib.sha256(image).hexdigest() == 'ccc05466ca3625524e3918a9965b73e12eb857a31ee79a4b9d15291ec3298850'
        assert subprocess.check_output([seed], input=source.with_suffix('.hex').read_bytes(), timeout=15) == image
        assert subprocess.check_output([nas, '0'], input=source.with_suffix('.nas0').read_bytes(), timeout=15) == image
        obj, audit = folder / 'audit.o', folder / 'audit'
        subprocess.run(['as', '--64', '-o', obj, source.with_suffix('.S')], check=True)
        assert not subprocess.check_output(['nm', '-u', obj]).strip()
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', obj, audit], check=True)
        assert audit.read_bytes() == image

    def run_tool(self, exe, data):
        with tempfile.TemporaryFile() as f:
            f.write(data)
            f.seek(0)
            return subprocess.run([exe], stdin=f, capture_output=True, timeout=15)

    def check_fixture(self, modules, **kwargs):
        source, expected = fixture(modules, **kwargs)
        actual = self.run_tool(self.producer, source)
        self.assertEqual(actual.returncode, 0, actual.stderr)
        self.assertEqual(actual.stdout, expected)
        return actual.stdout

    def reject(self, data, status=2):
        actual = self.run_tool(self.producer, data)
        self.assertEqual(actual.returncode, status)
        self.assertEqual(actual.stdout, b'')

    def test_empty(self):
        self.check_fixture([])

    def test_cross_module(self):
        entry = bytes.fromhex('e8 00000000 89c7 b83c000000 0f05')
        answer = bytes.fromhex('b82a000000 c3')
        out = self.check_fixture([(entry, 1, [(0, 'main')], [(1, 'answer', 1)]),
                                  (answer, 16, [(0, 'answer')], [])], base=0x400078)
        l0 = self.run_tool(self.layout, out)
        self.assertEqual(l0.returncode, 0)
        image = self.run_tool(self.link, l0.stdout)
        self.assertEqual(image.returncode, 0)
        self.assertEqual(image.stdout, bytes.fromhex('e813000000') + entry[5:] + b'\0'*10 + answer)
        # Independent test ELF writer, not production Crystal.
        n = 120 + len(image.stdout)
        elf = struct.pack('<16sHHIQQQIHHHHHH', b'\x7fELF\x02\x01\x01'+bytes(9),
                          2,62,1,0x400078,64,0,0,64,56,1,0,0,0)
        elf += struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,n,n,4096)
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)/'app'
            p.write_bytes(elf+image.stdout)
            p.chmod(0o700)
            self.assertEqual(subprocess.run([p], timeout=5).returncode,42)

    def test_more_than_256_symbols_and_64k(self):
        data = bytes(range(256))*300
        out = self.check_fixture([(data, 1, [(i, f's{i}') for i in range(300)], [(0,'s299',0)])])
        l0 = self.run_tool(self.layout, out)
        self.assertEqual(l0.returncode, 0)
        image = self.run_tool(self.link, l0.stdout)
        self.assertEqual(image.returncode, 0)
        self.assertEqual(image.stdout, pack(0x400000+299)+data[8:])

    def test_random(self):
        rng = random.Random(420)
        for _ in range(30):
            mods = [(rng.randbytes(64), 1 << rng.randrange(5), [(0, f'm{i}.s')], [(0, 'm0.s', 0)])
                    for i in range(rng.randrange(1,10))]
            self.check_fixture(mods)

    def test_duplicate_unresolved_bad_name(self):
        for ss, rr in [([(0,'a'),(1,'a')],[]), ([(0,'a')],[(0,'b',0)]),
                       ([(0,'')],[]), ([(0,'a-b')],[]), ([(0,'a\0b')],[]),
                       ([(0,'a')],[(0,'a',19)])]:
            self.reject(fixture([(bytes(8),1,ss,rr)])[0])

    def test_downstream_rejection(self):
        for modules in [[(bytes(8),3,[(0,"a")],[])],
                        [(bytes(8),1,[(9,"a")],[])],
                        [(bytes(8),1,[(0,"a")],[(2,"a",0)])]]:
            out = self.check_fixture(modules)
            self.assertEqual(self.run_tool(self.layout,out).returncode,2)
        out = self.check_fixture([(bytes(256),1,[(255,"a")],[(0,"a",2)])])
        l0 = self.run_tool(self.layout,out)
        self.assertEqual(l0.returncode,0)
        self.assertNotEqual(self.run_tool(self.link,l0.stdout).returncode,0)

    def test_name_32_bytes(self):
        self.check_fixture([(bytes(8),1,[(0,'x'*32)],[(0,'x'*32,0)])])

    def test_truncated_tables_and_magic(self):
        data,_ = fixture([(bytes(8),1,[(0,'a')],[(0,'a',0)])])
        for n in [0,7,47,48,79,80,119,120,167]:
            self.reject(data[:n])
        self.reject(b'XXXXXXXX'+data[8:])
        self.reject(data[:24]+pack(U64)+data[32:],3)

    def test_io(self):
        valid, _ = fixture([])
        actual = subprocess.run([self.producer], input=valid, capture_output=True, timeout=15)
        self.assertEqual((actual.returncode, actual.stdout), (1, b''))
        with tempfile.TemporaryFile() as inp, open('/dev/full','wb') as full:
            inp.write(valid)
            inp.seek(0)
            self.assertEqual(subprocess.run([self.producer], stdin=inp, stdout=full, timeout=15).returncode,1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
