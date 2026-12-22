"""Paired execution from a verified disc and a relocated C build."""
from pathlib import Path
from itertools import product
from collections import Counter
from random import Random
import sys
from battle_cpu import BASE,PARTY,WORK,MASK,Machine,signed,STACK
from dispatch_test import compile_one
from combat_index import INDEX,COMMON,SYM,script
from verify import load,DEFAULT
CTX=0x80151000
VOID={'sort_pairs','build_queue','rank_party','skill_base','status_attempt','add_money','talk_result'}
class Combat(Machine):
    def external(self,pc,r):
        a,b,c=r[4:7]
        key=pc-BASE
        if key==0x9c80c:
            val=next(self.stream)
            self.log.append(('draw',val))
            return val
        if key==SYM['gear']:
            if not STACK-512<=c<=STACK-4:raise ValueError('gear output pointer')
            self.log.append(('gear',a,b))
            self.put(c,self.opt.get('effect',0x100) if b==6 else a%8)
            return 0
        if key==SYM['special_skill']:
            self.log.append(('special',a,b,self.get(a+24)))
            return 0
        if key==SYM['attack_column']:
            self.log.append(('column',a))
            return self.opt['col']
        for name in ('dungeon_mode','exit_blocked','current_slot','free_slot','talk_target'):
            if key==SYM[name]:
                self.log.append(name)
                return self.opt.get(name,16 if name in ('current_slot','talk_target') else 0)
        for name,n in [('mark_slot',2),('deactivate',1),('adjust_count',1),('clean_group',0),
                       ('clean_ui',0),('reinforce',2),('copy_enemy',2)]:
            if key==SYM[name]:
                self.log.append((name,*r[4:4+n]))
                if name=='mark_slot':self.put(PARTY+124*a+14,b,2)
                if name=='deactivate':self.put(PARTY+124*a+12,0,2)
                return 0
        raise ValueError(f'Unmapped PC {pc:08X}')

def verify(exe,data):
    if (Path(__file__).resolve().parents[1] / 'linker' / 'combat.ld').read_text()!=script():raise ValueError('Stale combat.ld')
    code=compile_one('combat',0x80300000)
    machines=[Combat(exe,data,x,INDEX,COMMON) for x in (None,code)]
    m=machines[0]
    counts=Counter()
    rng=Random(20261221)
    def put(addr,v,n=2):
        for cpu in machines:cpu.put(addr,v,n)
    def get(addr,n=2):return m.get(addr,n)
    def slot(i):return PARTY+124*i
    def check(ok,details=''):
        if not ok:raise ValueError(f'Independent check failed {details} after {counts}')
    def run(name,*args,expected=None,draws=(0,),nd=None,**options):
        results=[]
        for cpu in machines:
            cpu.stream=iter(draws)
            cpu.opt=options
            try:r,log,changes=cpu.run(name,*args)
            except Exception as exc:raise ValueError(f'{name} {args} compiled={cpu is not m}: {exc}') from exc
            results.append((None if name in VOID else r,log,changes))
        if results[0]!=results[1] or (expected is not None and r!=expected&MASK) or (nd is not None and sum(e[0]=='draw' for e in log)!=nd):
            raise ValueError(f'{name}{args} draws={draws} expected {expected} nd={nd} opt={options}, results={results}')
        counts[name]+=1
        return r
    def roster(positions):
        for i,s in enumerate(positions):put(PARTY+0xbf0+2*i,s)
    def states(active):
        for i in range(24):
            put(slot(i)+12,int(i in active))
            put(slot(i)+14,0)
            put(slot(i)+16,113)
            put(slot(i)+21,4,1)
            put(slot(i)+58,12,1)
            put(slot(i)+59,8,1)
    for size in range(15):
        v=[(i,rng.randrange(-2,3)) for i in range(size)]
        for i,(s,k) in enumerate(v):put(CTX+4*i,s);put(CTX+4*i+2,k)
        start=size//4
        run('sort_pairs',start,size,CTX)
        check([get(CTX+4*i) for i in range(size)]==[s for s,k in v[:start]+sorted(v[start:],key=lambda p:p[1])])
    positions=[1,0,6,8,-1,7]
    roster(positions)
    states(range(24))
    for i in range(24):
        pos=positions.index(i) if i in positions else -1
        run('find_position',i,expected=pos)
        run('back_row',i,expected=-1 if pos<0 else int(pos>=3))
    for phase in range(16):
        put(PARTY+0x128e,phase*16+7)
        value=min(phase,16-phase)
        run('phase_value',expected=value)
        for i,speed,cmd in product((0,7,9,16),(1,4,13,40),(4,7)):
            put(slot(i)+58,speed,1);put(slot(i)+21,cmd,1)
            result=2*speed+((speed+1)//2 if i==0 else 0)+(value//2 if cmd==7 else 0)
            run('initiative',i,draws=[phase+256],expected=result+phase,nd=1)
    for mode,flag,n in product((0,0x8000,0xc000),(0,0x2000),range(9)):
        positions=[1,0,6,8,9,7]
        roster(positions)
        states(range(16,16+n))
        put(WORK,flag);put(WORK+2,mode)
        put(slot(6)+14,0x10 if n%2 else 0)
        if n>2:put(slot(17)+14,0x4000)
        stream=[rng.randrange(32768) for _ in range(24)] if n!=4 else [3]*24
        party=[] if flag or mode==0xc000 else [i for i in positions if not get(slot(i)+14)]
        foes=[] if mode==0x8000 else list(range(16,16+n))
        pair=[(s,24+(6 if s in positions[:3] else 0)+(stream[j]&15)) for j,s in enumerate(party)]
        pair+=[(s,24+(stream[len(party)+2*j+1]&15)) for j,s in enumerate(foes)]
        order=sorted(pair,key=lambda x:-x[1])
        run('build_queue',draws=stream,nd=len(party)+2*len(foes))
        for i,(s,k) in enumerate(order):
            run('turn_slot',i,expected=s)
            check(get(WORK+14+4*i)==(-k&65535))
        run('last_turn',expected=len(order)-1)
        run('count_live',16,8,expected=n-int(n>2))
        run('living_enemies',expected=n-int(n>2))
    print('PASS  initiative, queue, ties and side restrictions',flush=True)
    states((16,17,20,22))
    positions=[1,0,6,8,-1,7]
    roster(positions)
    put(slot(6)+14,0x8000);put(slot(20)+14,0x4000)
    for v in range(256):
        for i,targets in [(0,[16,17,22]),(16,[1,0,8,7])]:
            run('random_opponent',i,draws=[v],nd=1,expected=targets[v%len(targets)])
    for mode in (0,-1,1,0x8000):
        put(WORK+0xd8,mode,4)
        for _ in range(12):
            stream=[rng.randrange(256) for _ in range(4)]
            run('rank_party',draws=stream,nd=4 if mode==1 else 0)
            targets=[1,0,8,7] if mode not in (0,-1) else []
            if mode==1:
                scores=stream[:2]+[v*3//4 for v in stream[2:]]
                targets=[i for _,i in sorted(zip(scores,targets),key=lambda p:-p[0])]
            check([get(WORK+0xac+4*j) for j in range(len(targets)+1)]==targets+[65535])
    states([16])
    roster([0,1,-1,-1,-1,-1])
    for ident,flag,mode,dung,blocked,spd in product((113,270),(0,256),(0,0x8000),(0,1),(0,1),(5,14,20)):
        put(slot(16)+16,ident);put(slot(0)+58,spd,1);put(WORK,flag);put(WORK+2,mode)
        for second in (0,9):
            result=0x145 if ident>255 or flag else 0x146 if dung and blocked else 0x144 if mode or spd>15 or not second else 0x145
            run('escape_result',draws=[3,second],expected=result,dungeon_mode=dung,exit_blocked=blocked)
    put(WORK,0);put(WORK+2,0)
    states([16])
    for mode,status,cmd,diff in product((0,-1,1),(0,0x10),(4,5,7,8,10,11),(-40,0,13,49,99)):
        put(WORK+0xd8,mode,4);put(slot(16)+14,status);put(slot(0)+21,cmd,1)
        put(slot(0)+84,40);put(slot(0)+88,45);put(slot(0)+96,31)
        put(slot(16)+92,40+diff);put(slot(16)+55,25,1)
        for v in (0,1,17,95,254,255):run('passes_accuracy',0,16,draws=[v])
    print('PASS  targeting, escape and accuracy',flush=True)
    for row,col in product(range(52),range(16)):
        byte=get(BASE+0xa9034+row*8+col//2,1)
        run('affinity_nibble',row,col,expected=(byte>>(0 if col%2 else 4))&15)
    for i in range(4):put(slot(0)+36+2*i,-1)
    for col in range(16):
        run('resolve_affinity',0,col,expected=8)
        run('resolve_affinity',16,col)
    for i in range(4):put(slot(0)+36+2*i,i)
    for col in range(16):run('resolve_affinity',0,col)
    for val,code in product((0,1,2,3,7,8,9,31,100,255,999,8192),range(16)):
        result=val*code//8 if code<=8 else val*(code-6)//2 if code<=12 else val//2 if code==13 else val
        run('scale_effect',val,code,expected=result)
    for mask in (0,1,4,0x10,0x8000,0xc000,65535):
        put(slot(16)+14,mask)
        for effect in [0,3,5,0x418,*[1<<i for i in range(16)]]:run('can_inflict',16,effect)
    states([16])
    def components(a,b):
        put(slot(a)+82,38);put(slot(a)+86,53);put(slot(b)+90,27)
        put(slot(a)+94,31);put(slot(b)+94,25)
        put(slot(a)+55,12,1);put(slot(b)+55,8,1)
        put(slot(a)+44,7)
        put(slot(b)+28,12)
        put(CTX,a,4);put(CTX+4,b,4)
        put(WORK+0xd4,0xffff)
    put(WORK+6,1)
    for a,b in ((0,16),(6,22),(17,0)):
        components(a,b)
        for cmd,stage,defense,roll in product((4,5),range(-4,5),(0,1,7,61,408),(0,63,64,255)):
            put(slot(a)+21,cmd,1)
            put(slot(b)+90,defense)
            put(WORK+126+2*(0 if a<16 else 1),stage)
            put(WORK+132+2*(0 if b<16 else 2 if b>=20 else 1),-stage)
            put(WORK+0xd4,65535)
            run('physical_base',a,b,draws=[roll],nd=int(a<4 and cmd!=4))
    print('PASS  affinities, condition conflicts and physical base',flush=True)
    for off in (126,132,144):
        for g in range(3):put(WORK+off+2*g,0)
    for a,b in ((0,16),(16,0)):
        components(a,b)
        for id in range(118):
            put(CTX+4,b,4)
            put(slot(a)+102,id,1)
            for draw in (0,63,64,255):
                put(WORK+0xd4,65535)
                run('skill_base',CTX,a if draw<64 else 32+id,draws=[draw,255-draw])
            for col in (0,1,3,7,12,15):
                put(CTX+4,b,4)
                run('status_attempt',CTX,id,col=col,draws=[id%32])
    print('PASS  skill calculations and status attempts',flush=True)
    for i,hp,delta in product((0,6,16,23),(0,1,50,500,999,1000,3000),(-3001,-10,0,1,999,1700)):
        put(slot(i)+24,700);put(slot(i)+28,300)
        for name in ('raw_hp_delta','hp_delta','hp_to_max','mp_delta','mp_to_max'):
            put(slot(i)+22,hp);put(slot(i)+26,hp)
            v=hp+delta
            want=v if name=='raw_hp_delta' else hp if name.startswith('mp') else max(0,min(v,700 if name=='hp_to_max' else 999 if i<16 else 32767))
            run(name,i,delta,expected=want)
            if name.startswith('mp'):check(get(slot(i)+26)==max(0,min(v,999 if name=='mp_delta' else 300)))
    for code,base in product(range(16),(0,1,4,11,24,105,201,992)):
        run('reward_scale',code,base,expected=code*base if code<8 else (code-7)*(base//8))
    for id in range(294):
        r=BASE+0xa5edc+26*id
        lev=get(r+6,1)
        for lv in (1,lev,max(0,lev-4),max(0,lev-24),lev+4,lev+8,99):run('experience',lv,id)
        run('money_reward',id)
        run('mag_reward',id)
        for offset,name in ((21,'item_roll'),(23,'extra_roll')):
            k=get(r+offset,1)&15
            enabled=k>0 and (offset==21 or id<185)
            for v in sorted({0,k*k//2,k*k//2+1,255}):
                success=enabled and v<=k*k//2
                expected=int(success) if offset==23 else get(r+22,1) if success else -1
                run(name,id,draws=[v],expected=expected,nd=int(enabled))
    for delta in (-1500000,-1,0,1,1999000):
        for name,cap,off in [('add_money',999999,0xba0),('add_mag',99999,0xba4)]:
            put(PARTY+off,50,4)
            run(name,delta)
            check(get(PARTY+off,4)==max(0,min(50+delta,cap)))
    for result,num,free in product(range(-1,12),(1,2,8),(-1,5)):
        states(range(16,16+num))
        put(WORK+0xa2,result);put(WORK,1);put(WORK+2,0);put(WORK+4,0)
        run('talk_result',free_slot=free)
    # Pin the interactive examples to the original code, including exact boundaries.
    states([16])
    roster([0,-1,-1,-1,-1,-1])
    components(0,16)
    put(slot(0)+58,16,1);put(slot(16)+58,19,1)
    run('initiative',0,draws=[5],expected=45)
    run('initiative',16,draws=[6],expected=44)
    put(WORK+0xd8,1,4);put(slot(0)+84,42);put(slot(16)+92,58)
    for roll in range(256):
        run('passes_accuracy',0,16,draws=[roll],expected=int(roll>=50))
    put(slot(0)+82,40);put(slot(16)+90,20)
    run('physical_base',0,16,expected=27)
    # Override power in test RAM only, leaving the source disc untouched.
    put(slot(0)+102,1,1);put(BASE+0xa9554+6+1,30,1)
    put(slot(0)+94,32);put(slot(16)+94,16);put(slot(16)+90,32)
    run('skill_base',CTX,0)
    check(get(CTX+24,4)==47,'magic example')
    run('experience',20,200,expected=66)
    run('money_reward',200,expected=66)
    run('mag_reward',200,expected=44)
    run('item_roll',200,expected=228,draws=[18])
    run('item_roll',200,expected=-1,draws=[19])
    # Exercise every status affinity on a common target.
    row=get(BASE+0xa5edc+26*113+15,1)
    for code in range(16):
        put(BASE+0xa9034+8*row,code<<4,1)
        put(CTX+4,16,4)
        run('status_attempt',CTX,1,col=0,draws=[0])
        check(get(CTX+4,4)==(0 if code in (13,14) else 16),'status target')
    check(len(counts)==len(INDEX))
    for a,b,n,_ in INDEX:print(f'{BASE+a:08X} {n:21} {counts[n]:5} cases')
    print(f'PASS  {sum(counts.values()):,} paired cases across {len(counts)} routines. External calls controlled.')
    print('Relocated code, no byte-match credit claimed.')
if __name__=='__main__':verify(*load(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT,'en-v1.1'))
