"""Run two C reconstructions against the verified disc with intercepted external calls."""
from pathlib import Path
import struct
import subprocess
import os
from check import ROOT, BUILD, tool
from verify import DEFAULT, load

MOVIE, BATTLE = 0x80046ff0, 0x8003022c
PLAYER, LOG, CONTEXT = 0x800461a0, 0x800923b4, 0x800b7404
UPDATE, UNKNOWN = 0x8003102c, 0x80029398
STACK, STATE = 0x801ff000, 0x80140000
MASK = 0xffffffff
MOVIES = [
    ('ATLUS', 218, 1, 0, 0), ('OP01', 285, 1, 0, 0),
    ('OP02_A', 830, 1, 0, 0), ('G_OVER00', 377, 1, 0, 24),
    ('TERMINAL', 61, 0, 16, 20), ('KONGO', 274, 1, 0, 0),
    ('END00', 349, 1, 0, 0)
]


def compile_one(name, start):
    vs = Path(os.environ.get('ProgramFiles','C:/Program Files')) / 'Microsoft Visual Studio'
    clang = tool('clang','SMT_CLANG',vs.glob('2022/*/VC/Tools/Llvm/x64/bin/clang.exe'))
    rust = Path.home() / '.rustup/toolchains'
    lld = tool('rust-lld','SMT_LLD',rust.glob('stable-*/lib/rustlib/*/bin/rust-lld' + ('.exe' if os.name=='nt' else '')))
    BUILD.mkdir(exist_ok=True)
    bc, elf = BUILD / (name+'.bc'), BUILD / (name+'.elf')
    subprocess.run([clang,'-cc1','-triple','mipsel-unknown-none-elf','-target-cpu','mips1',
                    '-target-abi','o32','-target-feature','+soft-float','-target-feature',
                    '+noabicalls','-O2','-ffreestanding','-emit-llvm-bc','-o',bc,ROOT/'src'/(name+'.c')],check=True)
    subprocess.run([lld,'-flavor','gnu','-T',ROOT/'linker'/(name+'.ld'),'-m','elf32ltsmip',
                    '-plugin-opt=mcpu=mips1',bc,'-o',elf],check=True)
    b = elf.read_bytes()
    entry, _, sh = struct.unpack_from('<III',b,24)
    if entry != start or b[:6] != b'\x7fELF\1\1' or struct.unpack_from('<HH',b,16) != (2,8):
        raise ValueError('Wrong entry point or ELF type')
    sections = {}
    for i in range(struct.unpack_from('<H',b,48)[0]):
        _,kind,flags,addr,off,size,*_ = struct.unpack_from('<10I',b,sh+40*i)
        if kind == 1 and flags & 2 and size:
            sections[addr] = b[off:off+size]
    return sections


def run(exe, start, sections, a, b, stub, gate=0, flags=0, change=False):
    # Only the integer instructions needed by these two functions are supported.
    reg = [0]*32
    reg[4],reg[5],reg[29],reg[31] = a & MASK,b & MASK,STACK,MASK
    reg[16] = 0x12345678
    mem = {CONTEXT: STATE}
    for j in range(3):
        mem[STATE+0x10000*j+8] = flags
        mem[STATE+0x10000*j+0x5bb2] = gate
    calls, writes = [], []
    def read(addr, size=4):
        if addr % size:
            raise ValueError(f'Unaligned read {addr:x}')
        if addr in mem:
            return mem[addr] & ((1 << (8*size))-1)
        for loc, block in sections.items():
            if loc <= addr and addr+size <= loc+len(block):
                return int.from_bytes(block[addr-loc:addr-loc+size], 'little')
        if 0x80010000 <= addr < 0x80014000:
            off = addr - 0x80010000 + 2048
            return int.from_bytes(exe[off:off+size],'little')
        raise ValueError(f'Unexpected read {addr:x}')
    pc, delayed, load_delay = start, None, None
    for _ in range(200):
        if pc == MASK:
            if reg[29] != STACK or reg[16] != 0x12345678:
                raise ValueError('Stack or saved register damaged')
            return calls,writes,reg[2] if start == MOVIE else None
        if pc in (PLAYER, LOG, UPDATE, UNKNOWN):
            if pc == PLAYER:
                calls.append((pc,*reg[4:8],*(read(reg[29]+i) for i in (16,20,24))))
            else:
                calls.append((pc,reg[4]))
                if change and pc in (UPDATE, UNKNOWN):
                    mem[CONTEXT] += 0x10000
            reg[2] = stub & MASK
            pc = reg[31]
            continue
        if not start <= pc < start+len(sections[start]):
            raise ValueError(f'Control left routine at {pc:08x}')
        w = read(pc)
        op,rs,rt,rd,sh,fn = w>>26,w>>21&31,w>>16&31,w>>11&31,w>>6&31,w&63
        u = w & 65535
        imm = (u^0x8000)-0x8000
        x,y = reg[rs],reg[rt]
        dest,delayed = delayed,None
        if load_delay:
            reg[load_delay[0]] = load_delay[1]
            load_delay = None
        if op == 0 and fn == 0: reg[rd] = y<<sh & MASK
        elif op == 0 and fn == 8: delayed = x
        elif op == 0 and fn == 33: reg[rd] = x+y & MASK
        elif op == 0 and fn == 37: reg[rd] = x|y
        elif op in (2,3):
            delayed = ((pc+4)&0xf0000000) | ((w&0x3ffffff)<<2)
            if op == 3: reg[31] = pc+8
        elif op in (4,5):
            if (x == y) == (op == 4): delayed = pc+4+4*imm
        elif op == 9: reg[rt] = (x+imm)&MASK
        elif op == 11: reg[rt] = int(x < (imm&MASK))
        elif op == 13: reg[rt] = x|u
        elif op == 15: reg[rt] = u<<16
        elif op in (33,35,36,37):
            val = read(x+imm,{33:2,35:4,36:1,37:2}[op])
            if op == 33: val = ((val^32768)-32768)&MASK
            load_delay = rt,val
        elif op == 43:
            addr = x+imm
            if addr%4: raise ValueError('Unaligned store')
            mem[addr] = y
            if not STACK-128 <= addr < STACK:
                writes.append((addr,y))
        else:
            raise ValueError(f'Unhandled instruction {w:08x} at {pc:08x}')
        reg[0] = 0
        pc = pc+4 if dest is None else dest
    raise ValueError('Instruction budget exceeded')


def verify_dispatch(exe):
    for name,addr,size in [('movie',MOVIE,244),('battle',BATTLE,112)]:
        off = addr - 0x80010000 + 2048
        src = {addr:exe[off:off+size]}
        rebuilt = compile_one(name,addr)
        if addr == MOVIE:
            paths = []
            for path,*_ in MOVIES:
                needle = ('\\'+path+'.STR;1').encode()+b'\0'
                paths.append(exe.index(needle)-2048+0x80010000)
            tests = []
            for n in [*range(9), 255,0x80000000,0xffffffff]:
                for arg in [0,1,2,0xabcdef01]:
                    for reply in [0,1,0x80000001,MASK]:
                        expected = ([(PLAYER,paths[n],*MOVIES[n][1:],0,arg)],[],reply) if n<7 else ([],[],MASK)
                        tests.append(((n,arg,reply),expected))
        else:
            tests = []
            for gate in (0,1,2,0x7fff,0x8000,0xffff):
                for flags in (0,1,0x20,0x80000000,MASK,0xffdf):
                    for change in (False,True):
                        step = 0x10000 if change else 0
                        calls = [(UPDATE,STATE),(UNKNOWN,STATE+step),(LOG,0x800108fc)]
                        stores = [] if gate else [(STATE+step*2+8, flags|0x20)]
                        tests.append(((0,0,123,gate,flags,change),(calls,stores,None)))
        for case,expected in tests:
            for label,code in [('disc',src),('compiled',rebuilt)]:
                actual = run(exe,addr,code,*case)
                if actual != expected:
                    raise ValueError(f'{name} {label} {case}: {actual} != {expected}')
        match = 'identical code bytes' if src[addr]==rebuilt[addr] else 'different code bytes'
        print(f'PASS  {name}   {len(tests)} cases, {match}, external functions stubbed')


if __name__ == '__main__':
    import sys
    verify_dispatch(load(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT,'en-v1.1')[0])
