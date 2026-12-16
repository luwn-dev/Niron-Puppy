"""Independent P1 audit, P0 differential comparison, and index coverage."""
import hashlib
import pathlib
import random
import struct
import subprocess
import tempfile
import unittest

import test_fusion_producer as p0

ROOT = pathlib.Path(__file__).resolve().parents[1]


def indexed(source):
    _, _, modules, symbols, relocations = struct.unpack_from('<5Q', source, 8)
    start = 48 + 32 * modules
    end = start + 40 * symbols + 48 * relocations
    ids = sorted(range(symbols), key=lambda i: source[start+i*40+8:start+i*40+40])
    return (b'NIRONP2\0' + source[8:end] +
            b''.join(p0.pack(i) for i in ids) + source[end:]), end


class IndexedTests(unittest.TestCase):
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

        source = ROOT / 'fusion/producer/indexed/x86_64-linux'
        cls.p1 = tool('p1', source.with_suffix('.hex'))
        cls.p0 = tool('p0', 'fusion/producer/x86_64-linux.hex')
        cls.layout = tool('l1', 'fusion/modules/x86_64-linux.hex')
        cls.link = tool('l0', 'fusion/link/x86_64-linux.hex')
        seed = tool('g0', 'genesis/seed/x86_64-linux.hex')
        nas = tool('nas', 'unified/x86_64-linux.hex')
        image = cls.p1.read_bytes()
        assert len(image) == 1050
        assert hashlib.sha256(image).hexdigest() == 'b2eb82fa0a7afdd7f76876c2826f8855a65c0bd915b2b124b013b1ecf6c76b0c'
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
            a = subprocess.run([exe], stdin=f, capture_output=True, timeout=30)
        return a.returncode, a.stdout

    def verify(self, modules, compare=True, **kwargs):
        src, expected = p0.fixture(modules, **kwargs)
        data, _ = indexed(src)
        self.assertEqual(self.run_tool(self.p1, data), (0, expected))
        if compare:
            self.assertEqual(self.run_tool(self.p0, src), (0, expected))
        status, manifest = self.run_tool(self.layout, expected)
        self.assertEqual(status, 0)
        status, image = self.run_tool(self.link, manifest)
        self.assertEqual(status, 0)
        return image

    def test_random(self):
        rng = random.Random(44)
        for _ in range(100):
            n = rng.randrange(1,30)
            names = [f'foo{j}' for j in range(n)]
            rng.shuffle(names)
            mods = [(rng.randbytes(64),1<<rng.randrange(4),[(0,name)],[(0,rng.choice(names),0)])
                    for name in names]
            self.verify(mods)

    def test_capacity(self):
        for n in (0,1,300,10000):
            mods = [(bytes(8*n),1,[(i*8,f's{i:05}') for i in reversed(range(n))],
                     [(i*8,f's{i:05}',0) for i in range(n)])]
            self.assertEqual(self.verify(mods, compare=n<=300),
                             b''.join(p0.pack(0x400000+8*i) for i in range(n)))

    def test_index_errors(self):
        src, _ = p0.fixture([(b'abcdefgh',1,[(0,'b'),(0,'a')],[(0,'a',0)])])
        data, end = indexed(src)
        for broken in (data[:end]+p0.pack(0,0)+data[end+16:],
                       data[:end]+p0.pack(0,1)+data[end+16:],
                       data[:end]+p0.pack(2,0)+data[end+16:],
                       data[:end+15]):
            self.assertEqual(self.run_tool(self.p1, broken), (2,b''))
        for names in (['a','a'],['a','bad-name'],['a',''],['a','a\0b']):
            src,_ = p0.fixture([(b'',1,[(0,n) for n in names],[])])
            self.assertEqual(self.run_tool(self.p1, indexed(src)[0]), (2,b''))

    def test_prefix_case_and_bounds(self):
        names = ['a','aa','A','a0','a_','a.','x'*32,'0']
        self.verify([(bytes(8*len(names)),1,[(i*8,n) for i,n in enumerate(names)],
                      [(i*8,n,0) for i,n in enumerate(reversed(names))])])
        for ss, rr in (([],[(0,'none',0)]), ([(0,'a')],[(0,'b',0)]),
                       ([(0,'a')],[(0,'a',19)])):
            src,_ = p0.fixture([(bytes(8),1,ss,rr)])
            self.assertEqual(self.run_tool(self.p1,indexed(src)[0]),(2,b''))

    def test_native_call(self):
        entry = bytes.fromhex('e8 00000000 89c7 b83c000000 0f05')
        answer = bytes.fromhex('b82a000000 c3')
        image = self.verify([(entry,1,[(0,'main')],[(1,'answer',1)]),
                             (answer,16,[(0,'answer')],[])],base=0x400078)
        self.assertEqual(image,bytes.fromhex('e813000000')+entry[5:]+b'\0'*10+answer)
        n = 120+len(image)
        elf = struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+bytes(9),
                          2,62,1,0x400078,64,0,0,64,56,1,0,0,0)
        elf += struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,n,n,4096)
        with tempfile.TemporaryDirectory() as d:
            app = pathlib.Path(d)/'app'
            app.write_bytes(elf+image)
            app.chmod(0o700)
            self.assertEqual(subprocess.run([app],timeout=5).returncode,42)


if __name__ == '__main__':
    unittest.main(verbosity=2)
