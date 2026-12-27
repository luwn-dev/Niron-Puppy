"""Linux x86-64 external test fixture. Run under unshare -Urn."""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import subprocess as sp
import tempfile

repo = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
profile = parser.add_mutually_exclusive_group()
profile.add_argument('--tinycc', type=Path)
profile.add_argument('--nironcc', type=Path, help='source of the freestanding NironCC compiler')
parser.add_argument('--reference', type=Path, help='existing hosted tinycc output directory')
args = parser.parse_args()


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage(root, name, data):
    dest = root / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    dest.chmod(0o600)


def prepare(root):
    for name in ['bootstrap/lite.hex', 'bootstrap/rung.nas3', 'bootstrap/pilot.rung',
                 'vendor/genesis/unified/x86_64-linux.hex', 'bridge/pp.c',
                 'bridge/tinycc/emit.c', 'bridge/tinycc/image.c', 'puppy/runtime/mini.c',
                 *['puppy/core/' + f for f in 'puppy.h arena.c buf.c diag.c lex.c type.c compile.c elf.c main.c'.split()]]:
        stage(root, name, (repo / name).read_bytes())
    if args.nironcc:
        stage(root, 'nironcc.c', args.nironcc.read_bytes())
        stage(root, 'example.c', b'int main(void) { return (2+5)*6; }\n')
    if args.tinycc:
        for line in (repo / 'bridge/tinycc/sources.sha256').read_text().splitlines():
            expected, name = line.split()
            data = (args.tinycc / name).read_bytes()
            require(hashlib.sha256(data).hexdigest() == expected, name)
            stage(root, 'tinycc/' + name, data)
        stage(root, 'tinycc/config.h', (repo / 'bridge/tinycc/host.h').read_bytes())
        for h in 'stdlib stdio stdarg string errno math fcntl setjmp time unistd sys/time dlfcn assert sys/mman inttypes'.split():
            stage(root, 'headers/' + h + '.h', b'')
    stage(root, 'g0', bytes.fromhex((repo / 'bootstrap/g0.hex').read_text()))
    require(digest(root / 'g0') == '6860b03081ae149f8fdf47935acb3572dbf2176050627f9a18fcb6e5515ecdc0', 'seed')
    (root / 'g0').chmod(0o700)


def run(root, argv, stdin=sp.DEVNULL, stdout=sp.DEVNULL):
    def isolate():
        os.chroot(root)
        os.chdir('/')
        os.umask(0o077)
    return sp.run(argv, env={}, stdin=stdin, stdout=stdout, stderr=sp.PIPE,
                  close_fds=True, preexec_fn=isolate, timeout=90)


def imports(raw):
    # This first image has no section table. Follow PT_DYNAMIC, DT_HASH,
    # DT_STRTAB and DT_SYMTAB instead of scanning for string literals.
    off = struct.unpack_from('<Q', raw, 32)[0]
    size, count = struct.unpack_from('<HH', raw, 54)
    headers = [struct.unpack_from('<II6Q', raw, off+i*size) for i in range(count)]
    def translate(addr):
        for kind, _, pos, va, _, length, _, _ in headers:
            if kind == 1 and va <= addr < va + length:
                return pos + addr - va
        raise ValueError('address outside load segments')
    dyn, = [h for h in headers if h[0] == 2]
    items = list(struct.iter_unpack('<QQ', raw[dyn[2]:dyn[2]+dyn[5]]))
    table = dict(items)
    def string(index):
        pos = translate(table[5]+index)
        return raw[pos:raw.index(b'\0', pos)].decode('ascii')
    libs = [string(value) for tag, value in items if tag == 1]
    require(libs == ['libc.so.6', 'libm.so.6'], 'review shared library change')
    count = struct.unpack_from('<I', raw, translate(table[4])+4)[0]
    names = []
    for i in range(1, count):
        name, _, _, section = struct.unpack_from('<IBBH', raw, translate(table[6]+i*table[11]))
        if section == 0:
            names.append(string(name))
    expected = (repo/'bridge/tinycc/imports.txt').read_text().splitlines()
    require(sorted(names) == expected, 'review changed imports: '+str(set(names)^set(expected)))
    print('TinyCC A:', len(names), 'imports from', ', '.join(libs))


def check(root):
    prepare(root)
    with (root / 'bootstrap/lite.hex').open('rb') as src, (root / 'lite').open('xb') as out:
        require(run(root, ['/g0'], src, out).returncode == 0, 'G0 failed')
    (root / 'lite').chmod(0o700)
    require(run(root, ['/lite', 'bad']).returncode == 2, 'argument check')
    mode = ['tcc'] if args.tinycc else (['ncc'] if args.nironcc else [])
    p = run(root, ['/lite'] + mode)
    require(p.returncode == 0, f'Lite failed {p.returncode} {p.stderr!r}')
    work = root / 'work'
    require(digest(work/'b') == digest(work/'c') == digest(work/'d'), 'Core mismatch')
    require(digest(work/'d') == '212c7ea4693f8617cfe5385012e96e475fe3abbf4d65a02c40d9cf5e888e1818', 'unexpected Core')
    require(run(root, ['/lite']).returncode == 1, 'existing work must be rejected')
    names = 'nas rung pilot a b c d pp emit image'.split()
    if args.tinycc:
        names.append('tcc-a')
    if args.nironcc:
        names.extend(['nironcc', 'example'])
    result = {}
    for name in names:
        path = work / name
        raw = path.read_bytes()
        offset = struct.unpack_from('<Q', raw, 32)[0]
        size, count = struct.unpack_from('<HH', raw, 54)
        interp = any(struct.unpack_from('<I', raw, offset+i*size)[0] == 3 for i in range(count))
        require(interp == (name == 'tcc-a'), f'PT_INTERP mismatch {name}')
        result[name] = digest(path)
        if args.reference and name not in ('nironcc', 'example'):
            ref = args.reference
            if name not in ('emit', 'image', 'tcc-a'):
                ref = ref / 'native'
            require(result[name] == digest(ref / ('core-'+name if len(name)==1 else name)), name)
    if args.tinycc:
        imports((work/'tcc-a').read_bytes())
        try:
            run(root, ['/work/tcc-a', '-v'])
        except FileNotFoundError:
            require((work / 'tcc-a').exists(), 'missing TinyCC')
        else:
            raise SystemExit('expected missing dynamic loader')
    return result


if __name__ == '__main__':
    interfaces = [l.split(':')[0].strip() for l in Path('/proc/net/dev').read_text().splitlines()[2:]]
    require(interfaces == ['lo'], 'use a private network namespace')
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        broken = tmp/'broken'
        prepare(broken)
        with (broken/'bootstrap/lite.hex').open('rb') as src, (broken/'lite').open('xb') as out:
            require(run(broken, ['/g0'], src, out).returncode == 0, 'decode')
        (broken/'lite').chmod(0o700)
        (broken/'puppy/core/arena.c').write_bytes(b'x' * 131072)
        require(run(broken, ['/lite']).returncode == 3, 'unit size limit')
        require(not (broken/'work/a').exists(), 'unexpected executable after failure')
        first = check(tmp/'first')
        second = check(tmp/'second')
        require(first == second, 'different outputs in fresh roots')
        for name, value in first.items():
            print(value, name)
        if args.nironcc:
            print('NironCC built and ran a static example returning 42 in both roots.')
        print('Two empty-root builds agree. TinyCC A still requires host runtime.' if args.tinycc
              else 'Two empty-root builds agree through Core and bridge tools.')
