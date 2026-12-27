"""Audit the Linux x86-64 G0 bytes and real pipe behavior."""
import hashlib
import os
from pathlib import Path
import signal
import struct
import subprocess as sp
import tempfile

root = Path(__file__).resolve().parents[1]
raw = bytes.fromhex((root / 'bootstrap/g0.hex').read_text())
digest = hashlib.sha256(raw).hexdigest()
if digest != '6860b03081ae149f8fdf47935acb3572dbf2176050627f9a18fcb6e5515ecdc0':
    raise SystemExit('unexpected seed digest')
header = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
if header != (b'\x7fELF\x02\x01\x01' + bytes(9), 2, 62, 1, 0x400078, 64, 0, 0, 64, 56, 1, 0, 0, 0):
    raise SystemExit('unexpected ELF64 header')
if struct.unpack_from('<II6Q', raw, 64) != (1, 5, 0, 0x400000, 0x400000, 220, 220, 4096):
    raise SystemExit('unexpected load segment')
offset = 0
for line in (root / 'docs/G0-MAP.md').read_text().splitlines():
    if line.startswith('| 0x'):
        _, start, data, meaning, _ = line.split('|')
        chunk = bytes.fromhex(data)
        if int(start, 16) != offset or not meaning.strip() or not chunk or raw[offset:offset+len(chunk)] != chunk:
            raise SystemExit(f'bad map at {offset}')
        offset += len(chunk)
if offset != len(raw) or offset != 220:
    raise SystemExit('incomplete map')
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'g0'
    exe.write_bytes(raw)
    exe.chmod(0o700)
    for data, status, prefix in [(b'41f', 2, b'A'), (b'41!', 2, b'A'), (b'4#x\n1', 0, b'A')]:
        p = sp.run([exe], input=data, capture_output=True, timeout=5)
        if (p.returncode, p.stdout) != (status, prefix):
            raise SystemExit('unexpected stream result')
    for restore, expected in [(True, -signal.SIGPIPE), (False, 1)]:
        rd, wr = os.pipe()
        os.close(rd)
        with os.fdopen(wr, 'wb') as out:
            p = sp.run([exe], input=b'41', stdout=out, restore_signals=restore, timeout=5)
        if p.returncode != expected:
            raise SystemExit(f'closed pipe returned {p.returncode}, expected {expected}')
print(f'G0: {offset} mapped bytes, RX ELF64, prefix and SIGPIPE checks passed, SHA-256 {digest}')
