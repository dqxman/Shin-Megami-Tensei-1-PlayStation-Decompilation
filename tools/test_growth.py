"""Differential growth tests. Original result state 9 is an additional integration check."""
from pathlib import Path
import sys,json,struct
from collections import Counter
from itertools import product
from battle_cpu import Machine,BASE,MASK,PARTY,WORK,STACK
from dispatch_test import BUILD,compile_one
from growth_index import INDEX,COMMON,script
from verify import DEFAULT,load
TASK,CTX=0x80160000,0x80161000

class Growth(Machine):
    pressed=-1
    def external(self,pc,r):
        k=pc-BASE;a,b,c,d=r[4:8]
        if k in (0x9c6bc,0x9c7dc):
            n=b if k==0x9c6bc else c
            assert n in (4,6,20,124)
            assert PARTY<=a<PARTY+24*124 or STACK-256<=a<STACK
            for i in range(a,a+n):
                self.put(i,0,1)
                if i<STACK-1024:self.dirty.add(i)
            return 0
        if k==0x1df7c:
            assert STACK-256<=a<STACK and b==90
            for i,v in enumerate([2,4,0x0605,0,123]):self.put(a+2*i,v,2)
            self.log.append('texture');return 0
        argc={0x18f40:2,0x3ffe4:1,0x684e8:0,0x1d534:10,0x1d478:6,0x21dbc:7,0x9d4fc:3,
            0x22394:5,0x4ea64:1,0x1241f4:1,0x1221a4:0,0x4eb7c:1,
            0x69b88:1,0x6b7d4:1,0x69b94:1,0x1217f0:2,0x11b124:2,0x405c4:0,0x40204:1}
        if k not in argc:raise ValueError(f'Unexpected call {pc:x}')
        args=[r[4+i] if i<4 else self.get(r[29]+i*4) for i in range(argc[k])]
        self.log.append((hex(k),args))
        if k==0x18f40:return int(b==self.pressed)
        if k==0x684e8:return 0x80158000
        return 0

def verify(exe,data):
    assert (Path(__file__).resolve().parents[1] / 'linker' / 'growth.ld').read_text()==script()
    code=compile_one('growth',0x80300000)
    cpu=[Growth(exe,data,c,INDEX,COMMON) for c in (None,code)]
    o=cpu[0];checks=Counter()
    def put(a,v,n=4):
        for m in cpu:m.put(a,v,n)
    def run(n,*args,want=None,void=False):
        results=[]
        for m in cpu:
            v,log,changes=m.run(n,*args)
            results.append((None if void else v,log,changes))
        if results[0]!=results[1] or (want is not None and v!=want&MASK):
            raise ValueError((n,args,want,str(results[0])[:450],str(results[1])[:450]))
        checks[n]+=1
        return v
    floors=[]
    for lv in range(1,100):
        t=run('threshold',lv,want=5*(lv**3-lv)//3)
        floors.append(t)
        for q in (-1,0,1):run('level_of',t+q,want=max(1,lv-(q<0)))
    for x in (1666499,1666500,9999999):run('level_of',x,want=99)
    for i in range(24):
        p=PARTY+124*i
        for j in range(0,124,4):put(p+j,0x55555555)
        run('reset_unit',p,i,void=True)
        run('level',i,want=1)
        run('record_id',i,want=i-32768 if i<4 else 0)
        for h in [0,1,0x4000,0x4001]:
            put(p+12,h,2);run('marked',i,want=bool(h&0x4000))
            for z in [0,1,0x100,0x2000,0x4000,0x8000,0xffff]:
                run('set_status',i,z,void=True);run('status',i,want=z)
                run('incapacitated',i,want=bool(z&0xc000))
                run('eligible',i,want=bool(h) and not(z&0xc000))
        run('set_hp',i,77,void=True);run('hp',i,want=77)
        run('set_mp',i,22,void=True);run('mp',i,want=22);run('max_mp',i,want=0)
        run('set_xp',i,100,void=True);run('set_level',i,4,void=True);run('level',i,want=4)
        run('reset_unit',p,i,void=True)
    print('PASS all thresholds, unit defaults and eligibility',flush=True)
    spells=[]
    for i,lv,intel,mag in product(range(4),range(1,100),[1,5,10,39,40],[1,5,10,40]):
        p=PARTY+124*i
        put(p+30,lv,1);put(p+55,intel,1);put(p+56,mag,1)
        n=run('known_count',i,want=min([0,20,12,11][i],((intel+1)//2+2*lv+mag)//8))
        spells.append([i,lv,intel,mag,n])
        if intel==mag==10:
            run('learn',i,void=True)
            run('learned',i,n,want=255)
            for j in range(n):run('learned',i,j,want=o.get(o.get(BASE+0xacc54+4*i)+j,1))
            for mask in [16,32,240]:run('count_skills',i,mask)
    for j,x in enumerate([0,255,72]):put(PARTY+4*124+103+j,x,1)
    for mask in (16,32,240):run('count_skills',4,mask)
    print('PASS spell counts, order and flags',flush=True)
    for n,off,getter in [('add_cash_reward',76,'cash_reward'),('add_mag_reward',80,'mag_pending'),('add_award',104,'award')]:
        for i in range(4 if off==104 else 1):
            args=[i] if off==104 else []
            put(WORK+off+4*i,50000)
            val=50000
            for v in [1,0,32767,32768,65535,-2]:
                run(n,*args,v,void=True);val+=((v&65535)^32768)-32768
                run(getter,*args,want=val)
    put(TASK+52,CTX)
    for k in range(6):put(PARTY+0xbf0+2*k,[0,5,1,3,-1,2][k],2)
    for i in range(4):put(PARTY+124*i+12,0x4001,2)
    enemy=PARTY+16*124
    vectors=[]
    for start in [1,8,20,75,96]:
        for i in range(4):put(PARTY+124*i+30,start+i,1)
        for x in range(294):
            put(enemy+16,x,2);put(enemy+14,0x81ff,2)
            for j in range(4):put(WORK+104+j*4,0)
            if x<255:put(PARTY+0x133a+4*x,999 if x%2 else 0,2)
            run('defeat',16,void=True)
            vals=[o.get(WORK+104+j*4) for j in range(4)]
            assert o.get(enemy+14,2)==0xc100
            if x<255:assert o.get(PARTY+0x133a+4*x,2)==(999 if x%2 else 1)
            vectors.append([x,start,vals])
    for i in (-1,0,3,4,15):run('defeat',i,void=True)
    print('PASS per-human awards for all 294 record slots',flush=True)
    menus=[]
    for i,cursor,key,v,points in product(range(4),range(6),[-1,4,6,5,7,13,14],[5,6,40],[1,2]):
        p=PARTY+i*124
        put(p+30,17,1);put(CTX+16,i,2);put(CTX+18,cursor,2);put(CTX+14,points,2)
        put(CTX+0x6c4,3,2);put(CTX+56,i%2,2)
        for j in range(6):
            put(CTX+20+2*j,5,2);put(CTX+32+4*j,p+48+j)
            put(p+48+j,v if j==cursor else 5,1)
        for m in cpu:m.pressed=key
        run('allocate',TASK,void=True)
        delta=int(key in [5,13] and v<40)-int(key in [7,14] and v>5)
        assert o.get(CTX+14,2)==points-delta and o.get(p+48+cursor,1)==v+delta
        assert o.get(CTX+18,2)==(cursor+(key==6)-(key==4))%6
        assert o.get(CTX+0x6c4,2)==(4 if points==delta else 3)
        assert o.get(p+22,2)==o.get(p+24,2) and o.get(p+26,2)==o.get(p+28,2)
        menus.append([i,cursor,key,v,points,points-delta,v+delta,o.get(p+24,2),o.get(p+28,2)])
    for m in cpu:m.pressed=-1
    for j in range(6):put(p+48+j,40,1)
    put(CTX+0x6c4,3,2);run('allocate',TASK,void=True);assert o.get(CTX+0x6c4,2)==4
    print('PASS point allocation, cursor wrap, undo, stat ceilings and full HP/MP',flush=True)
    assert set(checks)=={row[2] for row in INDEX}
    # Use the actual OV0 dispatch table at state 9, with dialogue and sound intercepted.
    grants=[]
    for i,(base,delta),(h,z) in product(range(4),[(0,10),(39,1),(40,0),(3,1500),(1616999,2),(9999998,200)],[(0x4001,0),(0x4001,0x4000),(0x4001,0x8000),(1,0),(0x4001,1)]):
        p=PARTY+124*i
        o.put(p,base);before=o.run('level_of',base)[0]
        o.put(p+30,before,1);o.put(p+12,h,2);o.put(p+14,z,2)
        o.put(CTX+0x1002,9,2);o.put(CTX+0x1024,i,2);o.put(WORK+104+i*4,delta)
        o.run('results',TASK)
        xp=min(9999999,base+delta) if h&0x4000 and not z&0xc000 else base
        lv=o.run('level_of',xp)[0]
        assert o.get(p)==xp and o.get(p+30,1)==lv
        assert o.get(CTX+0x1002,2)==(10 if lv>before else 11)
        if lv>before:assert o.get(0x8012529a,2)==lv-before
        grants.append([base,delta,h,z,xp,lv])
    (BUILD/'growth-verified.json').write_text(json.dumps([floors,spells,vectors,menus,grants]))
    exact=[(n,b-a) for j,(a,b,n,_) in enumerate(INDEX) if code[0x80300000+4096*j]==o.m[a:b]]
    print('Exact sections',exact)
    print(f'PASS {sum(checks.values()):,} paired checks across {len(checks)} functions and {len(grants)} original result checks.')
if __name__=='__main__':verify(*load(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT,'en-v1.1'))
