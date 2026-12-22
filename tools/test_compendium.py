"""Run the 27 compendium routines on matching English input states."""
from pathlib import Path
from itertools import product
from collections import Counter
import sys
from verify import DEFAULT,load
from dispatch_test import compile_one
from battle_cpu import Machine,BASE,MASK
from compendium_index import INDEX,COMMON,script

def verify(exe,data):
    if (Path(__file__).resolve().parents[1] / 'linker' / 'compendium.ld').read_text()!=script():raise ValueError('Stale linker script')
    code=compile_one('compendium',0x80300000)
    cpus=[Machine(exe,data,x,INDEX,COMMON) for x in (None,code)]
    counts=Counter()
    def run(name,*args,want=None,roll=None):
        results=[]
        for cpu in cpus:
            cpu.draw=roll
            r,log,changes=cpu.run(name,*args)
            results.append((None if want is None else r,log,changes))
        if results[0]!=results[1] or (want is not None and r!=want&MASK) or log!=(() if roll is None else ('draw',)):
            raise ValueError((name,args,want,roll,results))
        counts[name]+=1
    def read(a,n=1):return cpus[0].get(BASE+a,n)
    for name,addr,size in [('demon_text',0xa3f20,310),('race_text',0xa5e3c,40),('skill_text',0xa5b18,118),('item_text',0xa51a8,256)]:
        for i in range(size):run(name,i,want=read(addr+i*4,4))
    for i in range(118):
        a=0xa9554+i*6
        for name,x in [('skill_affinity',read(a)&15),('skill_flags',read(a)&240),('skill_cost',read(a+3)),
                       ('skill_effect',read(a+4,2)),('skill_power',read(a+1))]:run(name,i,want=x)
    def hits(row,v):
        if row==15:return 32768
        return next(i for i in range(9) if (t:=read(0xa9904+row*9+i)) and t>=v)
    for row in range(16):
        for v in range(1 if row==15 else 256):
            run('count_from_row',row,want=hits(row,v),roll=v if row<15 else None)
    def derive(level,stats):
        slot=0x80151000
        for cpu in cpus:
            cpu.put(slot+30,level,1)
            for j,val in enumerate(stats):cpu.put(slot+54+j,val,1)
        s,i,m,v,a,_=stats
        values=(3*s+(v+2)//4+max(0,level-19),a+(s+2)//4,2*v+(s+2)//4+max(0,level//2-9),
                a+(i+4)//8,m+(i+4)//8,i+(m+4)//8)
        for name,args in [('derive_stats',(level,slot+54,slot+78)),('refresh_stats',(slot,))]:
            for cpu in cpus:
                for j in range(10):cpu.put(slot+78+2*j,0xfeed,2)
            run(name,*args)
            actual=[cpus[0].get(slot+78+2*j,2) for j in range(10)]
            if actual!=[0xfeed,0xfeed,*values[:2],0xfeed,0xfeed,*values[2:]]:raise ValueError((level,stats,values,actual))
    for i in range(294):
        a=0xa5edc+i*26
        r=[read(a+j) for j in range(26)]
        for name,want in [('race_id',r[0]),('base_hp',read(a+2,2)),('base_mp',read(a+4,2)),
            ('exchange_group',read(0xaca1c+r[0])),('affinity_row',r[15]),('attack_pattern',r[16]),
            ('formation_code',r[14]>>4),('record_low',r[14]&15),('experience_code',r[21]>>4),
            ('drop_code',r[21]&15),('money_code',r[23]>>4),('mag_code',r[23]&15),
            ('drop_item',r[22]),('alignment_byte',r[13])]:
            run(name,i,want=want)
        derive(r[6],r[7:13])
        row=r[16]&15
        for v in ([0] if row==15 else [0,31,32,127,128,159,160,191,192,255]):
            run('normal_count',i,want=hits(row,v),roll=None if row==15 else v)
    run('race_id',-1,want=-1)
    for i in range(295,310):run('race_id',i,want=read(0xa9a2c+i-294))
    for level,x in product([0,1,18,19,20,21,22,23,99,127,255],range(41)):
        derive(level,[x,40-x,x,40-x,x,0])
    if len(counts)!=len(INDEX):raise ValueError('Incomplete coverage')
    identical=[]
    for k,(a,b,n,_) in enumerate(INDEX):
        rebuilt=code[0x80300000+4096*k]
        if rebuilt==cpus[0].m[a:b]:identical.append(n)
        print(f'{BASE+a:08X} {n:18} {counts[n]:5} cases')
    print('Identical bytes in relocated test sections',identical)
    print(f'PASS  {sum(counts.values()):,} paired cases across {len(counts)} routines.')
if __name__=='__main__':verify(*load(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT,'en-v1.1'))
