"""Inject Linux syscall outcomes without a host loader. Requires Unicorn 2.1."""
from pathlib import Path
import struct
import unicorn as u
from unicorn import arm64_const as arm, riscv_const as rv

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1


def model(name, initial, data, fault):
    raw = bytes.fromhex((ROOT/'bootstrap'/('g0-'+name+'.hex')).read_text())
    size = {'arm64': 292, 'rv64': 304, 'rv64c': 254}[name]
    if len(raw) != size or struct.unpack_from('<QQ', raw, 96) != (size, size):
        raise SystemExit(f'{name} image or load segment size changed')
    if name == 'arm64':
        cpu = u.Uc(u.UC_ARCH_ARM64, u.UC_MODE_ARM)
        stack, number = arm.UC_ARM64_REG_SP, arm.UC_ARM64_REG_X8
        regs = [getattr(arm, 'UC_ARM64_REG_X'+str(i)) for i in range(29)]
        args = regs[:3]
        trap = b'\x01\x00\x00\xd4'
        pc = arm.UC_ARM64_REG_PC
    else:
        cpu = u.Uc(u.UC_ARCH_RISCV, u.UC_MODE_RISCV64)
        stack, number = rv.UC_RISCV_REG_SP, rv.UC_RISCV_REG_A7
        regs = [getattr(rv, 'UC_RISCV_REG_X'+str(i)) for i in range(1,32)]
        args = regs[9:12]
        trap = b'\x73\x00\x00\x00'
        pc = rv.UC_RISCV_REG_PC
    for reg in regs:
        cpu.reg_write(reg, initial)
    cpu.mem_map(0x400000,4096)
    cpu.mem_map(0x800000,4096)
    cpu.reg_write(stack,0x801000)
    cpu.mem_write(0x400000,raw)
    output = bytearray()
    inputs = list(data)
    interrupted = set()
    codes = []

    def step(c, addr, size, _):
        if size!=4 or c.mem_read(addr,size)!=trap:
            return
        nr = c.reg_read(number)
        fd, buf, count = [c.reg_read(r) for r in args]
        if nr == 93:
            codes.append(fd)
            c.emu_stop()
            return
        if nr not in (63,64) or fd!=nr-63 or count!=1 or buf!=0x800ff0:
            raise RuntimeError((nr,fd,buf,count))
        if nr not in interrupted:
            interrupted.add(nr)
            result = -4
        elif fault and nr == fault[0]:
            result = fault[1]
        elif nr == 63:
            result = int(bool(inputs))
            if result:
                c.mem_write(buf, bytes([inputs.pop(0)]))
        else:
            output.extend(c.mem_read(buf,1))
            result = 1
        c.reg_write(args[0],result & MASK)
        c.reg_write(pc,addr+4)

    cpu.hook_add(u.UC_HOOK_CODE,step)
    cpu.emu_start(struct.unpack_from('<Q',raw,24)[0], 0, count=5000)
    return codes, bytes(output)


for name in ('arm64','rv64','rv64c'):
    for init in (0, MASK, 0x123456789abcdef):
        for data,fault,status,out in [
            (b'a#x\r\nF01',None,0,b'\xaf\x01'), (b'0',None,2,b''),
            (b'42!',None,2,b'B'), (b'00',(64,0),1,b''),
            (b'00',(64,-28),1,b''), (b'00',(63,-9),1,b''),
            (b'00',(64,-260),1,b'')]:
            if model(name,init,data,fault)!=([status],out):
                raise SystemExit((name,init,data,fault))
    print(name,'21 simulated syscall cases passed')
