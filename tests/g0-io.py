"""Apache-2.0. Optional syscall model for the strict x64 seeds. Needs unicorn 2."""
from pathlib import Path
from struct import unpack_from
import unicorn as u
from unicorn.x86_const import (UC_X86_INS_SYSCALL, UC_X86_REG_RAX as A,
    UC_X86_REG_RBX as B, UC_X86_REG_RDX as D, UC_X86_REG_RDI as DI,
    UC_X86_REG_RSI as SI, UC_X86_REG_RSP as SP, UC_X86_REG_RBP as BP,
    UC_X86_REG_RCX as C, UC_X86_REG_R11 as R11)

ROOT = Path(__file__).resolve().parents[1]


def model(raw, data, fault, initial):
    cpu = u.Uc(u.UC_ARCH_X86, u.UC_MODE_64)
    cpu.mem_map(0x400000, 4096)
    cpu.mem_write(0x400000, raw)
    cpu.mem_map(0x800000, 4096)
    for r in A, B, D, DI, SI, BP:
        cpu.reg_write(r, initial)
    cpu.reg_write(SP, 0x800f00)
    out = bytearray()
    inputs = list(data)
    codes = []
    attempts = [0, 0]

    def syscall(c, unused):
        num = c.reg_read(A)
        if num == 60:
            codes.append(c.reg_read(DI))
            c.emu_stop()
            return
        if num not in (0, 1) or c.reg_read(DI) != num or c.reg_read(D) != 1:
            raise ValueError('bad syscall or arguments')
        attempts[num] += 1
        ptr = c.reg_read(SI)
        if attempts[num] <= 2:
            result = -4  # EINTR on both read and write
        elif fault and num == fault[0]:
            result = fault[1]
        elif num == 0:
            result = int(bool(inputs))
            if result:
                c.mem_write(ptr, bytes([inputs.pop(0)]))
        else:
            out.extend(c.mem_read(ptr, 1))
            result = 1
        c.reg_write(C, 0xabc123)
        c.reg_write(R11, 0x246)
        c.reg_write(A, result & ((1 << 64) - 1))

    cpu.hook_add(u.UC_HOOK_INSN, syscall, None, 1, 0, UC_X86_INS_SYSCALL)
    cpu.emu_start(unpack_from('<Q', raw, 24)[0], 0, count=10000)
    return codes, bytes(out)


for name in ('vendor/genesis/genesis/seed/x86_64-linux.hex',
             'vendor/genesis/genesis/seed/experimental/x86_64-linux.hex',
             'bootstrap/g0.hex'):
    image = bytes.fromhex((ROOT / name).read_text())
    for reg in (0, 0xffffffffffffffff, 0x0123456789abcdef):
        for state, fault, rc, output in (
                (b'B#\xff\r\n0fe', None, 0, b'\xb0\xfe'),
                (b'f', None, 2, b''), (b'42x', None, 2, b'B'),
                (b'00', (1, 0), 1, b''), (b'00', (1, -28), 1, b''),
                (b'00', (0, -9), 1, b''), (b'0a', (1, -260), 1, b'')):
            if model(image, state, fault, reg) != ([rc], output):
                raise SystemExit((name, state, fault, reg))
    print(len(image), 'bytes: 21 simulated syscall cases passed')
