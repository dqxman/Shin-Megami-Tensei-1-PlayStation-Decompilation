import struct
from pathlib import Path

def functions(path):
    b = Path(path).read_bytes()
    if b[:6] != b'\x7fELF\x01\x01' or struct.unpack_from('<HH', b, 16) != (1, 8):
        raise ValueError('Expected a little-endian MIPS ELF32 relocatable object')
    off = struct.unpack_from('<I', b, 32)[0]
    stride, count = struct.unpack_from('<HH', b, 46)
    sections = [struct.unpack_from('<10I', b, off+i*stride) for i in range(count)]
    def contents(s):
        return b[s[4]:s[4]+s[5]]
    result = {}
    for s in sections:
        if s[1] != 2:
            continue
        names = contents(sections[s[6]])
        for n, addr, size, info, _, ndx in struct.iter_unpack('<IIIBBH',contents(s)):
            if info & 15 != 2 or not ndx:
                continue
            name = names[n:names.index(b'\0', n)].decode()
            if any(r[1] in (4, 9) and r[7] == ndx and r[5] for r in sections):
                raise ValueError(f'Relocations require a linker before comparing {name}')
            result[name] = contents(sections[ndx])[addr:addr+size]
    return result
