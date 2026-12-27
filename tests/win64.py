"""Audit the new PE on Linux, execute it on native Windows."""
from pathlib import Path
import struct
import subprocess as sp
import sys
import tempfile

import g0

base = g0.ROOT/'bootstrap/g0-win64'
encoded = base.with_suffix('.hex').read_bytes()
raw = bytes.fromhex(encoded.decode())
pe = struct.unpack_from('<I', raw, 60)[0]
section = pe + 24 + 240
if (len(raw) != 1024 or raw[pe:pe+4] != b'PE\0\0'
        or struct.unpack_from('<HH', raw, pe+4) != (0x8664,1)
        or struct.unpack_from('<III', raw, section+12) != (4096,512,512)
        or struct.unpack_from('<I', raw, section+36)[0] != 0x60000020):
    raise SystemExit('unexpected PE layout')
with tempfile.TemporaryDirectory() as tmp:
    app = Path(tmp)/'g0.exe'
    if sys.platform != 'win32':
        obj = Path(tmp)/'audit.o'
        sp.run(['as','--64','-o',obj,base.with_suffix('.S')],check=True)
        sp.run(['objcopy','-O','binary','-j','.text',obj,app],check=True)
        if app.read_bytes()!=raw:
            raise SystemExit('PE assembly mismatch')
        print('PE assembly and layout passed')
    else:
        app.write_bytes(raw)
        def check(data):
            proc = sp.run([app], input=data, capture_output=True, timeout=15)
            if (proc.returncode,proc.stdout) != g0.reference(data):
                raise SystemExit(f'failed {data[:60]!r}: {proc.returncode}, {proc.stdout[:32]!r}')
        for count,data in enumerate(g0.cases(False),1):
            check(data)
        check(encoded)
        with base.with_suffix('.hex').open('rb') as src:
            if sp.check_output([app], stdin=src, timeout=15) != raw:
                raise SystemExit('file reproduction failed')
        with app.open('rb') as readonly:
            if sp.run([app],input=b'FF',stdout=readonly,timeout=15).returncode != 1:
                raise SystemExit('expected output error')
        print(count,'native Windows cases plus self and I/O passed')
