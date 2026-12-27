"""Re-link each RV64 seed and run it against the common parser oracle."""
from pathlib import Path
import subprocess as sp
import tempfile
import g0

def audit(work, compressed):
    base = g0.ROOT / 'bootstrap/g0-rv64'
    name = 'g0-rv64c' if compressed else 'g0-rv64'
    arch = 'rv64ic' if compressed else 'rv64i'
    extra = ['--defsym', 'RVC=1'] if compressed else []
    sp.run(['riscv64-linux-gnu-as', *extra, '-march='+arch, '-mabi=lp64',
            '-o', work/'seed.o', base.with_suffix('.S')], check=True)
    sp.run(['riscv64-linux-gnu-ld', '--no-relax', '-m', 'elf64lriscv',
            '-Ttext=0x400000', '-e', 'image', '-o', work/'seed.elf', work/'seed.o'], check=True)
    sp.run(['riscv64-linux-gnu-objcopy', '-O', 'binary', '-j', '.text',
            work/'seed.elf', work/'image'], check=True)
    g0.exercise(base.with_name(name), ['qemu-riscv64'], work/'image', False)

for c in (False, True):
    with tempfile.TemporaryDirectory() as tmp:
        audit(Path(tmp), c)
