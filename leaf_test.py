"""Small integer MIPS interpreter for the leaf tests only. No BIOS or game execution."""
from random import Random
import struct

MASK = 0xffffffff
PTR = 0x80100000


def signed(x):
    return (x ^ 0x80000000) - 0x80000000


def execute(words, a, b, memory):
    r = [0] * 32
    r[4], r[5], r[31] = a & MASK, b & MASK, MASK
    pc, delayed, pending, lo = 0, None, None, None
    written = []
    for _ in range(4096):
        if not 0 <= pc < len(words):
            raise ValueError('Execution left function without returning')
        w = words[pc]
        op, fn = w >> 26, w & 63
        rs, rt, rd, shift = (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31
        u = w & 65535
        imm = (u ^ 32768) - 32768
        x, y = r[rs], r[rt]
        next_pc, delayed = delayed, None
        if pending is not None:
            dest, value = pending
            r[dest] = value
            pending = None
        if op == 0:
            if fn == 0: r[rd] = y << shift
            elif fn == 2: r[rd] = y >> shift
            elif fn == 3: r[rd] = signed(y) >> shift
            elif fn == 8 and rs == 31: delayed = -1
            elif fn == 0x18: lo = (x * y) & MASK
            elif fn == 0x12 and lo is not None: r[rd] = lo
            elif fn == 0x21: r[rd] = x + y
            elif fn == 0x23: r[rd] = x - y
            elif fn == 0x25: r[rd] = x | y
            elif fn == 0x2a: r[rd] = int(signed(x) < signed(y))
            else: raise ValueError(f'Unsupported special instruction {w:08X}')
            r[rd] &= MASK
        elif op in (4, 5, 6):
            if (x == y, x != y, signed(x) <= 0)[op-4]:
                delayed = pc+1+imm
        elif op == 9: r[rt] = (x + imm) & MASK
        elif op == 12: r[rt] = x & u
        elif op == 13: r[rt] = x | u
        elif op == 15: r[rt] = u << 16
        elif op in (35, 36, 41, 43):
            offset = x + imm - PTR
            size = {35:4, 36:1, 41:2, 43:4}[op]
            if offset < 0 or offset+size > len(memory) or offset % size:
                raise ValueError(f'Invalid memory access at offset {offset}')
            if op in (35,36):
                pending = (rt, int.from_bytes(memory[offset:offset+size], 'little'))
            else:
                val = y.to_bytes(4, 'little')[:size]
                written.append((offset, val))
                memory[offset:offset+size] = val
        else: raise ValueError(f'Unsupported instruction {w:08X}')
        r[0] = 0
        if next_pc == -1:
            return r[2], written
        pc = pc+1 if next_pc is None else next_pc
    raise ValueError('Instruction limit exceeded')


def bcd(v):
    return (v // 10) * 16 + v % 10


def cases(name):
    rng = Random(1640)
    if name == 'cd_position_to_sector':
        for sector in [-150, -1, 0, 24, 360, 16548, 56310, 449849] + [rng.randrange(56311) for _ in range(1500)]:
            mins, rest = divmod(sector + 150, 4500)
            secs, frame = divmod(rest, 75)
            yield PTR, 0, bytes(map(bcd, (mins, secs, frame))), sector & MASK
    elif name == 'limit_bonus':
        for a in range(-128,128):
            for b in range(-128,128):
                yield a, b, b'', min(b, 40-a) & MASK
    elif name == 'integer_power':
        for a in [0,1,2,3,10,-1,-3,0x7fffffff,0x80000000,0xffffffff]:
            for b in range(-2,33):
                yield a, b, b'', pow(a, max(b,0), 1 << 32)
    elif name in ('pack_slot','select_field'):
        edges = [0, 1, 2, 3, 4, 10, 15, 16, 31, 127, 128, 255, 256, 32767, 32768, 65535, 0x7fffffff, 0x80000000, MASK]
        for a in edges:
            for b in edges + list(range(0,256,16)):
                yield a, b, b'', None
        for _ in range(1200):
            yield rng.getrandbits(32),rng.getrandbits(32),b'',None
    else:
        for b in [0,1,0xff,0x12345678,MASK] + [rng.getrandbits(32) for _ in range(50)]:
            yield PTR, b, rng.randbytes(0xe14), None


def test(name, original, compiled):
    def decode(data):
        return struct.unpack(f'<{len(data)//4}I', data)
    target, rebuilt = decode(original), decode(compiled)
    void = name.startswith(('write_', 'clear_', 'set_', 'reset_'))
    for i,(a,b,mem,expected) in enumerate(cases(name),1):
        old, writes = execute(target,a,b,bytearray(mem))
        new, new_writes = execute(rebuilt,a,b,bytearray(mem))
        if writes != new_writes or (not void and old != new) or (expected is not None and old != expected):
            raise ValueError(f'{name} case {i} failed for {a}, {b}: {old}, {new}, expected {expected}')
    return i
