"""Paired original and rebuilt inventory calls with deterministic synthetic party state."""
from pathlib import Path
from itertools import product
from collections import Counter
from random import Random
import json, sys
from verify import DEFAULT,load
from battle_cpu import Machine,PARTY,BASE,MASK
from dispatch_test import compile_one,BUILD
from inventory_index import INDEX,COMMON,script

OUT=0x80160000
class Inventory(Machine):
    def __init__(self,exe,data,compiled):
        super().__init__(exe,data,compiled,INDEX,COMMON)
        self.m[0x117790:0x121790]=data[0xe000:0x18000]
        if not compiled:
            for a,e,_,_ in INDEX:
                if a>=0x117790:
                    for j in range(a,e,4):self.code[BASE+j]=self.get(BASE+j)
    def external(self,pc,r):
        a,b,c=r[4:7]
        if pc==0x8009c6bc:
            if b not in (6,20):raise ValueError(b)
            c,b=b,0
        elif pc!=0x8009c7dc or c!=16:raise ValueError(f'Unmapped {pc:x}')
        if not (PARTY<=a< PARTY+496 or OUT<=a<OUT+256):raise ValueError(a)
        self.m[a-BASE:a-BASE+c]=bytes([b&255])*c
        self.dirty.update(range(a,a+c))
        return 0

def verify(exe,data):
    if (Path(__file__).resolve().parents[1] / 'linker' / 'inventory.ld').read_text()!=script():raise ValueError('Stale linker script')
    code=compile_one('inventory',0x80300000)
    cpus=[Inventory(exe,data,k) for k in (None,code)]
    orig=cpus[0]
    count=Counter()
    rng=Random(107)
    def put(a,v,n=1):
        for c in cpus:c.put(a,v,n)
    def run(n,*args,want=None,void=False):
        results=[]
        for c in cpus:
            r,log,changes=c.run(n,*args)
            results.append((None if void else r,log,changes))
        if results[0]!=results[1] or (want is not None and r!=want&MASK):
            raise ValueError((n,args,want,str(results)[:1200]))
        count[n]+=1
        return r
    def savegear(eq,i=0):
        for j,x in enumerate(eq):put(PARTY+124*i+32+2*j,x,2)
    def party(ids):
        for i in range(4):
            put(PARTY+i*124+12,int(i in ids),2)
            savegear([0,64,96,120,144,160,80],i)
        for j in range(6):put(PARTY+0xbf0+j,-1,2)
    def bag(vals):
        for j in range(256):
            x=(j*17+43)&255
            put(PARTY+0xc08+j*2,x);put(PARTY+0xc09+j*2,vals.get(x,0))
    party([0,1,3])
    run('unpack_six',0x800a86b8,OUT,void=True)
    run('add_six',0x800a86b8,0x800a86c4,OUT,void=True)
    for i in range(256):
        for j in range(15):run('item_field',i,j,OUT,void=True)
        run('category',i)
        for flag in (0,1):
            put(PARTY+0xe08+236//8,flag<<4)
            for offset,n in enumerate(('buy_value','sell_value')):
                run(n,i,want=orig.get(0x800a82b4+4*i+2*offset,2)*(10 if flag else 100))
    for i in range(228,240):run('gem_item',i)
    for ids in product(range(228,240),repeat=3):run('gem_result',*ids)
    for i in range(4):
        run('present',i)
        for j in range(9):
            run('set_gear',i,j,12+j,void=True);run('get_gear',i,j,want=12+j if j<7 else 0)
    party([0,1,3])
    run('members',OUT,0,4,want=3);run('human_count',want=3)
    for v in [0,1,2,4,8,16,32,64,128,256,512,1024,65535]:run('first_bit',v)
    for eq in [[-1]*7,[40,64,96,120,144,160,82]]:
        savegear(eq)
        run('marked_items',0,OUT);run('marked',0)
    for sx in [0,1,2]:
        put(PARTY+18,sx,2);run('wearer_code',0,want=sx)
        for v in [0,64,128,192,240]:run('sex_check',sx,v)
    for v in [0,111,112,143,144,255]:
        put(PARTY+99,v);run('alignment',0,want=int(v>=112)+int(v>=144))
    matrix=[]
    for sx,al in product(range(2),range(3)):
        put(PARTY+18,sx,2);put(PARTY+99,[0,128,255][al])
        for mask in range(8):run('align_check',al,mask)
        matrix.append([run('can_wear',0,i) for i in range(176)])
    print('PASS  Properties, prices, gem combinations and access checks.',flush=True)
    bag({239:1,240:3});run('gem_count',want=0);run('any_regular',want=1)
    bag({240:3});run('any_regular',want=0)
    party([0,1,3]);bag({0:4,25:1,228:5,238:9,239:2,240:1,176:2,195:1})
    run('sword_count',want=1);run('gem_count',want=2)
    for mask in [1,127,128,256,512,1024,2047]:
        for addr in [0,OUT]:run('filter_bag',mask,addr)
    for i in [0,64,80,96,120,144,160,176,254]:
        run('equipped_count',OUT,i,want=3 if i<176 else 0)
        run('owned_count',i)
    for i in range(256):
        run('bag_count',i)
        for delta,want in [(110,99),(-105,0)]:run('change_count',i,delta,want=want)
    print('PASS  Bag limits, counts and menu filtering.',flush=True)
    cases=[]
    for k in range(192):
        eq=[rng.randrange(lo,hi) if rng.random()>.2 else -1 for lo,hi in [(0,64),(64,80),(96,120),(120,144),(144,160),(160,176),(80,96)]]
        if k<8:eq=[[0,64,96,122,144,160,80],[-1]*7,[63,78,117,141,157,173,-1],[63,79,119,143,159,175,-1]][k%4]
        t=k%3;lev=rng.randrange(1,100);back=k//4%2
        stats=[rng.randint(1,40) for j in range(6)]
        if k==0:stats=[10]*6;lev=20
        put(PARTY+11,t);put(PARTY+30,lev)
        for j,v in enumerate(stats):put(PARTY+48+j,v)
        savegear(eq)
        put(PARTY+0xbf0,-1 if back else 0,2);put(PARTY+0xbf6,0 if back else -1,2)
        run('refresh_row',0,void=True)
        values=[orig.get(PARTY+j,2) for j in [24,28,82,84,86,88,90,92,94,96]]
        effective=[orig.get(PARTY+54+j,1) for j in range(6)]
        resist=[orig.run('resolve',0,j)[0] for j in range(16)]
        cases.append([eq,stats,lev,t,back,effective,values,resist])
        for j,n in enumerate('strength intelligence magic vitality agility luck'.split()):run(n,0,want=effective[j])
        for j,n in enumerate('attack accuracy attack accuracy defense evasion magic_attack magic_effect'.split()):
            run(n,0,*([j//2] if j<4 else []),want=values[j+2])
        if k<12:
            run('sum_bonuses',PARTY+32,PARTY+60,void=True)
            run('cap_bonuses',PARTY,void=True)
            run('armor_totals',PARTY+32,OUT,OUT+4,void=True)
            run('human_stats',PARTY,void=True)
            run('refresh',0,void=True);run('row_scale',0,back,void=True)
    for status,hp,mp,n in product([0,1,0x4000,0x8000],[1,96,99,103],[0,28,30],['magic_stone','bead','thermos']):
        for j in range(6):put(PARTY+0xbf0+2*j,[0,1,-1,3,-1,-1][j],2)
        for i in (0,1,3):
            a=PARTY+124*i
            for off,v in [(14,status),(22,hp),(24,99),(26,mp),(28,30)]:put(a+off,v,2)
        put(OUT+4,0,4);put(OUT+12,1,4)
        run(n,OUT,void=True)
        expected=hp if status&0xc000 or hp>=99 or n=='thermos' else min(99,hp+24) if n=='magic_stone' else 99
        assert orig.get(PARTY+22,2)==expected
        assert orig.get(PARTY+26,2)==(min(30,mp+5) if n=='thermos' and not status&0xc000 else mp)
    if set(count)!={x[2] for x in INDEX}:raise ValueError('Coverage')
    (BUILD/'inventory-verified.json').write_text(json.dumps([cases,matrix]))
    exact=[n for i,(a,b,n,_) in enumerate(INDEX) if code[0x80300000+4096*i]==orig.m[a:b]]
    print('Identical relocated sections',exact)
    print(f'PASS  {sum(count.values()):,} paired checks across {len(count)} functions.')
if __name__=='__main__':verify(*load(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT,'en-v1.1'))
