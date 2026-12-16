"""P2 native in-place disk index construction, independent and P1/L1/L0 oracles."""
import hashlib
import pathlib
import random
import resource
import signal
import struct
import subprocess
import tempfile
import unittest

import test_fusion_producer as p0
from test_fusion_producer_indexed import indexed

ROOT = pathlib.Path(__file__).resolve().parents[1]


class SortTests(unittest.TestCase):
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

        source = ROOT / 'fusion/producer/sort/x86_64-linux'
        cls.p2 = tool('p2', source.with_suffix('.hex'))
        cls.p1 = tool('p1', 'fusion/producer/indexed/x86_64-linux.hex')
        cls.p0 = tool('p0', 'fusion/producer/x86_64-linux.hex')
        cls.layout = tool('l1', 'fusion/modules/x86_64-linux.hex')
        cls.link = tool('l0', 'fusion/link/x86_64-linux.hex')
        seed = tool('g0', 'genesis/seed/x86_64-linux.hex')
        nas = tool('nas', 'unified/x86_64-linux.hex')
        image = cls.p2.read_bytes()
        assert len(image) == 1295
        assert hashlib.sha256(image).hexdigest() == '9236594677b5c04730fffb36d125ab3155dd986c3d1d876a0bbe3225f3aeb220'
        assert subprocess.check_output([seed], input=source.with_suffix('.hex').read_bytes(), timeout=15) == image
        assert subprocess.check_output([nas, '0'], input=source.with_suffix('.nas0').read_bytes(), timeout=15) == image
        obj, audit = folder / 'audit.o', folder / 'audit'
        subprocess.run(['as', '--64', '-o', obj, source.with_suffix('.S')], check=True)
        assert not subprocess.check_output(['nm', '-u', obj]).strip()
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', obj, audit], check=True)
        assert audit.read_bytes() == image

    def sort(self, data, **kwargs):
        with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out:
            inp.write(data)
            inp.seek(0)
            a = subprocess.run([self.p2], stdin=inp, stdout=out, timeout=60, **kwargs)
            out.seek(0)
            return a.returncode, out.read()

    def run_tool(self, exe, data):
        with tempfile.TemporaryFile() as f:
            f.write(data)
            f.seek(0)
            a = subprocess.run([exe], stdin=f, capture_output=True, timeout=60)
        return a.returncode, a.stdout

    def verify(self, modules, compare=True, **kwargs):
        source, expected = p0.fixture(modules, **kwargs)
        sorted_data = indexed(source)[0]
        self.assertEqual(self.sort(source), (0, sorted_data))
        self.assertEqual(self.run_tool(self.p1, sorted_data), (0, expected))
        if compare:
            self.assertEqual(self.run_tool(self.p0, source), (0, expected))
        status, manifest = self.run_tool(self.layout, expected)
        self.assertEqual(status, 0)
        status, image = self.run_tool(self.link, manifest)
        self.assertEqual(status, 0)
        return image

    def test_random(self):
        rng = random.Random(137)
        for _ in range(100):
            n = rng.randrange(1,70)
            names = [f'a{i}' for i in range(n)]
            rng.shuffle(names)
            mods = [(rng.randbytes(64),1<<rng.randrange(4),[(0,name)],[(0,rng.choice(names),0)])
                    for name in names]
            self.verify(mods)

    def test_capacity(self):
        rng = random.Random(137)
        for n in (0,1,2,3,7,8,9,300,10000):
            ids = list(range(n))
            rng.shuffle(ids)
            mods = [(bytes(8*n),1,[(i*8,f's{i:05}') for i in ids],
                     [(i*8,f's{i:05}',0) for i in range(n)])]
            self.assertEqual(self.verify(mods, compare=n<=300),
                             b''.join(p0.pack(0x400000+8*i) for i in range(n)))

    def test_names_and_order(self):
        names = ['a','aa','A','a0','a_','a.','x'*32,'0']
        for ns in (names,sorted(names),sorted(names,reverse=True)):
            self.verify([(bytes(8*len(ns)),1,[(i*8,n) for i,n in enumerate(ns)],
                          [(i*8,n,0) for i,n in enumerate(reversed(ns))])])
        for bad in (['a','a'],['a','bad-name'],['a',''],['a','a\0b']):
            src,_ = p0.fixture([(b'',1,[(0,n) for n in bad],[])])
            self.assertEqual(self.sort(src)[0],2)

    def test_header_and_downstream(self):
        src,_ = p0.fixture([(bytes(8),1,[(0,'a')],[(0,'a',0)])])
        for n in (0,7,47,48,79,80,119,120,167):
            self.assertEqual(self.sort(src[:n]),(2,b''))
        self.assertEqual(self.sort(b'XXXXXXXX'+src[8:]),(2,b''))
        self.assertEqual(self.sort(src[:24]+p0.pack(p0.U64)+src[32:]),(3,b''))
        for ss,rr in (([],[(0,'missing',0)]), ([(0,'a')],[(0,'a',19)])):
            source,_ = p0.fixture([(bytes(8),1,ss,rr)])
            status, data = self.sort(source)
            self.assertEqual(status,0)
            self.assertEqual(self.run_tool(self.p1,data),(2,b''))

    def test_output_contract(self):
        src,_ = p0.fixture([])
        with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out:
            inp.write(src)
            inp.seek(0)
            out.write(b'keep')
            out.flush()
            self.assertEqual(subprocess.run([self.p2],stdin=inp,stdout=out,timeout=10).returncode,2)
            out.seek(0)
            self.assertEqual(out.read(),b'keep')
            self.assertEqual(subprocess.run([self.p2],stdin=inp,stdout=inp,timeout=10).returncode,2)
            inp.seek(0)
            self.assertEqual(inp.read(),src)
            self.assertEqual(subprocess.run([self.p2],stdin=inp,capture_output=True,timeout=10).returncode,2)
            with tempfile.TemporaryDirectory() as d:
                path = pathlib.Path(d)/'append'
                with path.open('a+b') as out_append:
                    self.assertEqual(subprocess.run([self.p2],stdin=inp,stdout=out_append,timeout=10).returncode,2)
            self.assertEqual(subprocess.run([self.p2],input=src,stdout=subprocess.DEVNULL,timeout=10).returncode,1)

    def test_disk_write_failure(self):
        src,_ = p0.fixture([(bytes(16),1,[(0,'a')],[])])
        def limit_size():
            signal.signal(signal.SIGXFSZ,signal.SIG_IGN)
            resource.setrlimit(resource.RLIMIT_FSIZE,(16,16))
        status, prefix = self.sort(src,preexec_fn=limit_size,restore_signals=False)
        self.assertEqual(status,1)
        self.assertEqual(len(prefix),16)


if __name__ == '__main__':
    unittest.main(verbosity=2)
