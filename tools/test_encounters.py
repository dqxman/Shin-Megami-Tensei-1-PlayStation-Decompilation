"""Run a paired disc/compiled test plus independent checks on key outputs."""
from collections import Counter
from itertools import product
from pathlib import Path
import sys
from verify import DEFAULT,load
from dispatch_test import compile_one
from battle_index import INDEX,script
from battle_cpu import Machine,BASE,FIELD,PARTY,WORK,REGIONS,CELLS,MASK

def verify(exe,data):
    if (Path(__file__).resolve().parents[1] / 'linker' / 'encounters.ld').read_text()!=script():
        raise ValueError('Regenerate linker script using battle_index.py')
    code=compile_one('encounters',0x80300000)
    machines=[Machine(exe,data),Machine(exe,data,code)]
    m=machines[0]
    counts=Counter()
    void={'set_meter','add_meter','step_meter','dungeon_region','init_enemy','reset_round_fields'}
    def put(addr,x,n=4):
        for cpu in machines:cpu.put(addr,x,n)
    def run(name,*args,expected=None,draw=0,mod=0,tile=0,draws=None):
        pair=[]
        for cpu in machines:
            cpu.draw,cpu.mod,cpu.tile,cpu.other=draw,mod,tile,0xab
            cpu.x,cpu.z=8,12
            v,log,writes=cpu.run(name,*args)
            pair.append((None if name in void else v,log,writes))
        if pair[0]!=pair[1] or (expected is not None and v!=expected&MASK) or (draws is not None and log.count('draw')!=draws):
            raise ValueError(f'{name}{args} draw={draw}, mod={mod}, want {expected}, draws={draws}: {pair}')
        counts[name]+=1
        return v
    def check(ok):
        if not ok:raise ValueError(f'Independent check failed after {counts}')
    def flags(f248=0,f255=0,f47=0):
        put(PARTY+0xe27,f248|f255<<7,1)
        put(PARTY+0xe0d,f47<<7,1)
    def cell(x,z,kind,param,row=2):
        n=(z//4*32+x//4)*2
        put(CELLS+n,kind<<8|param,2)
        put(REGIONS+n,row<<8|0x5b,2)
    meter=PARTY+0xe2a
    for f in (0,1,32,33,0x80000020,MASK):
        put(FIELD+8,f)
        run('take_battle_request',expected=bool(f&32))
        check(m.get(FIELD+8)==f&~32)
        run('take_battle_request',expected=0)
    for k in [*range(16),0x1000b,-1]:
        run('tile_allows_check',tile=k,expected=(k&65535) not in (11,13))
    for i,face in product(range(4),range(4)):
        dx,dz=[(0,-1),(1,0),(0,1),(-1,0)][i]
        for off,value in [(0x80,dx),(0x84,dz),(0x88,0),(0x8c,0),(0x86,face*1024)]:
            put(FIELD+0x5b00+off,value,2)
        run('relative_turn',expected=1+(i-face)%4)
    for f in range(256):
        put(PARTY+0xe08+f//8,0xa5,1)
        run('flag',f,expected=(0xa5>>(f&7))&1)
    for x,z,kind,special in product((0,3,4,7,124,127),(0,4,16,127),(1,10,31),(0,1)):
        flags(f47=special)
        cell(x,z,kind,137)
        run('area_type',x,z,expected=kind)
        run('area_parameter',x,z,expected=137)
        run('area_rate',x,z,expected=m.get(BASE+0xa2774+kind,1))
        run('dungeon_region',x,z,WORK+8,WORK+12)
        check(m.get(WORK+8)==2+9*(special and kind in (10,31)) and m.get(WORK+12)==0xab)
    for v in range(256):run('random_byte',draw=0x5a00+v,expected=v,draws=1)
    for x,d in product(range(-10,134),(0,1,2,3,4,5,10)):run('rounded_div',x,d)
    for val in (0,1,2500,2550,2551,65535,-1):
        run('set_meter',val)
        run('get_meter',expected=val&65535)
        for delta in (-65535,-2550,-1,0,1,2550,32767):
            put(meter,val,2)
            run('add_meter',delta)
            check(m.get(meter,2)==max(0,min(2550,(val&65535)+delta)))
    records=m.get(BASE+0xb72a0)
    table=BASE+0xa91d4
    ids=sorted({m.get(table+i,1) for i in range(896)})
    check(len(ids)==182 and records==BASE+0xa5edc)
    for row in range(56):
        levels=[m.get(records+26*m.get(table+16*row+i,1)+6,1) for i in range(16)]
        for lim in [0,min(levels),min(levels)+1,255]:run('contains_lower',row,lim,expected=min(levels)<lim)
        for i in range(256):run('pick_enemy',row,draw=i,expected=m.get(table+16*row+i%16,1),draws=1)
    for enemy in ids:
        src=records+26*enemy
        level=m.get(src+6,1)
        run('level_byte',enemy,expected=level)
        k=m.get(src+14,1)>>4
        run('size_code',enemy,expected=k)
        for i,delta in enumerate((-3,-2,-1,0,0,1,2,3)):
            run('group_count',enemy,draw=248+i,expected=k-7 if k>=8 else max(1,min(8,k+delta)),draws=int(k<8))
        for slot in range(16,24):
            dst=PARTY+124*slot
            for cpu in machines:cpu.m[dst-BASE:dst-BASE+124]=b'\xcd'*124
            run('init_enemy',slot,enemy)
            check(m.get(dst+16,2)==enemy and m.get(dst+11,1)==slot and m.get(dst+30,1)==level)
            for j in range(6):check(m.get(dst+48+j,1)==m.get(dst+54+j,1)==m.get(src+7+j,1))
    for status,level in product((0,128),(0,1,2,50)):
        put(PARTY+0x128c,status,2)
        put(PARTY+30,level,1)
        run('suppressed',42,expected=bool(status and level>1))
    put(PARTY+0x128c,0,2)
    for rate,param in product((0,1,91,102,120,255),range(128)):
        run('meter_delta',rate,param,expected=(rate+10+(param+5)//4)//3)
    for base,param,i in product((0,1,100,150,235,254,255),range(128),range(16)):
        run('low_four_check',base,param,draw=i,expected=base+(10+(param+5)//4)*i>=255)
    for f248,f255,block,kind,param,mod in product((0,1),(0,1),(0,1),(0,1,10,16),(0,7,127),(0,1)):
        flags(f248,f255)
        put(PARTY+0x128c,128*block,2)
        cell(8,12,kind,param)
        rate=m.get(BASE+0xa2774+kind,1)
        delta=0 if block or f255 or not rate else (rate+10+(param+5)//4)//3
        put(meter,123,2)
        run('step_delta',expected=delta)
        after=0 if f255 or (not block and not rate) else 123
        check(m.get(meter,2)==after)
        put(meter,123,2)
        run('step_meter')
        check(m.get(meter,2)==(123 if f248 else after+delta))
        for i in range(16):
            want=(rate*3//2 if mod else rate)+(10+(param+5)//4)*i>=255
            run('alternate_check',mod=mod,draw=i,expected=want and not (block or f255),draws=int(not(block or f255)))
            run('gated_check',rate,param,draw=i,expected=not f255 and rate+(10+(param+5)//4)*i>=255)
            if block or f255:run('meter_check',1,mod=mod,draw=i,expected=0,draws=0)
    flags()
    put(PARTY+0x128c,0,2)
    for n,mod,i in product((0,1,9,10,11,100,999,1000,1700,1701,2549,2550),(0,1),range(256)):
        put(meter,n,2)
        run('meter_check',1,mod=mod,draw=i,expected=10*i<(3*n//2 if mod else n),draws=1)
        if i<16:run('meter_check',0,mod=mod,draw=i,expected=n//10+11*i>=255,draws=1)
    for groups in (0,1,2,65535):
        put(WORK+6,groups,2)
        run('two_groups',expected=bool(groups))
        for slot in range(24):run('slot_group',slot,expected=0 if slot<16 else 2 if groups and slot>=20 else 1)
        for cpu in machines:cpu.m[WORK-BASE:WORK-BASE+0x120]=b'\xff'*0x120
        run('reset_round_fields')
        check(m.get(WORK,2)==0xff7f and m.get(WORK+4,2)==0 and not any(m.m[WORK-BASE+120:WORK-BASE+156]))
    for i,(a,b,name,_) in enumerate(INDEX):
        check(counts[name]>0)
        print(f'{BASE+a:08X} {name:24} {counts[name]:6} cases   {b-a:4} original / {len(code[0x80300000+4096*i]):4} test bytes')
    print(f'PASS  {sum(counts.values()):,} paired cases across {len(counts)} entries. External calls controlled.')
    print('Relocated test code. No byte-match credit claimed.')
if __name__=='__main__':verify(*load(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT,'en-v1.1'))
