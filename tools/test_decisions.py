"""Compare original English PS1 code against relocated C, with repeatable input streams."""
from pathlib import Path
from itertools import product
from collections import Counter
import sys
from verify import DEFAULT,load
from dispatch_test import compile_one
from battle_cpu import Machine,BASE,PARTY,WORK,MASK
from decisions_index import INDEX,COMMON,script
CTX=0x80151000
JUMPS=0x80152000
STORE=0x8010d610
RECORD=0x800a5edc
RET=set('choose_column pattern choice skill_at target_type can_act full_hp support_target talk_profile group_base first_active score_a score_b talk_resource alignment_band compatible find_in_roster gift_amount request_amount'.split())

class Decisions(Machine):
    def external(self,pc,r):
        if pc==BASE+0x9c80c:
            value=next(self.stream)
            self.log.append(('draw',value))
            return value
        if pc==BASE+0x64570:
            self.log.append(('inventory extra',r[4]))
            return 0
        raise ValueError(f'Unknown call {pc:08X}')

def verify(exe,data):
    if (Path(__file__).resolve().parents[1] / 'linker' / 'decisions.ld').read_text()!=script():raise ValueError('Stale decisions.ld')
    code=compile_one('decisions',0x80300000)
    cpus=[Decisions(exe,data,x,INDEX,COMMON) for x in (None,code)]
    counts=Counter()
    def check(ok,desc=''):
        if not ok:raise ValueError(f'Failed {desc} at {counts}')
    def put(addr,val,n=2):
        for cpu in cpus:cpu.put(addr,val,n)
    def get(addr,n=2):return cpus[0].get(addr,n)
    def run(name,*args,rolls=(),expected=None):
        results=[]
        for cpu in cpus:
            cpu.stream=iter(rolls)
            try:r,log,writes=cpu.run(name,*args)
            except Exception as e:raise ValueError(f'{name} {args} {rolls} compiled={cpu is cpus[1]}') from e
            results.append((r if name in RET else None,log,writes))
        if results[0]!=results[1] or (expected is not None and r!=expected&MASK) or tuple(z[1] for z in log if z[0]=='draw')!=tuple(rolls):
            raise ValueError(f'{name} {args} {rolls} expected {expected}, got {results} after {counts}')
        counts[name]+=1
        return r
    def slot(i):return PARTY+i*124
    def rec(i,n):return get(RECORD+i*26+n,1)
    def state(i,active=1,status=0,id=113,hp=100):
        for off,val in [(12,active),(14,status),(16,id),(18,rec(id,0)),(22,hp),(24,100),(98,0x8000)]:put(slot(i)+off,val)
        put(slot(i)+30,rec(id,6),1)
        put(slot(i)+21,0xee,1);put(slot(i)+102,0xcc,1);put(BASE+0x10d7c8+i*2,-1)
    def flag(k,on):
        addr=PARTY+0xe08+k//8
        put(addr,(get(addr,1)&~(1<<(k%8)))|(on<<(k%8)),1)
    def ctx(x=2,y=3):
        put(CTX+16,JUMPS,4);put(CTX+96,x,4);put(CTX+100,y,4)
        put(CTX+0x88,0,4)
    def jumped(index):
        want=0 if index is None else 1000+index
        check(get(CTX+0x88)==get(CTX+0x8a)==want,'script jump')
    for i in range(16):put(JUMPS+2*i,1000+i)
    def column(row,v):
        return next(i for i,x in enumerate(row) if x and v<=x)
    rows=[[get(BASE+0xa98a0+4*i+j,1) for j in range(4)] for i in range(25)]
    for row,values in enumerate(rows):
        for v in range(256):
            run('choose_column',1,row,rolls=[v],expected=column(values,v))
    for i in range(16):
        put(slot(16)+14,1<<i)
        run('can_act',16,expected=int(not (1<<i)&0xf078))
    for i in range(118):run('target_type',i,expected=get(BASE+0xa9554+i*6+2,1))
    for hp in (0,1,99,100,101):
        state(16,hp=hp);run('full_hp',16,expected=int(hp>=100))
    for i in range(16,24):state(i,0)
    for i in range(294):
        row=rec(i,17)
        run('pattern',i,expected=row)
        run('talk_profile',i,expected=rec(i,25))
        for j in range(3):run('skill_at',i,j,expected=rec(i,18+j))
        for v in sorted({0,255,*[t for x in rows[row] if x for t in (x,min(255,x+1))]}):
            col=column(rows[row],v)
            run('choice',i,rolls=[v],expected=col)
            state(16,id=i)
            put(BASE+0x1251d0,0)
            run('enemy_commands',rolls=[v])
            skill=rec(i,17+col) if col else 255
            mode=get(BASE+0xa9554+6*skill+2,1)
            usable=(skill<106 or 115<=skill<=117) and mode not in (128,130)
            want=(7 if skill<64 else 11) if usable else 10
            check(get(slot(16)+21,1)==want,(i,v,skill,mode))
    for i in range(16,24):state(i,1,id=247)
    for enabled in (0,1):
        flag(248,enabled);put(BASE+0x1251d0,0)
        run('enemy_commands',rolls=[255]*8)
        check([get(slot(i)+21,1) for i in range(16,24)]==([11]*8 if enabled else [11,10,10,11,10,10,11,10]))
    flag(248,0)
    for i in range(16,24):state(i,0)
    for a,b in product((0,4,8,0x10,0x8000),(0,1,4,0x4000)):
        state(16,status=a);state(17,status=b,hp=50);state(18,status=1,hp=40)
        run('support_target',42,expected=18 if b&0xc000 else 17)
        run('support_target',47,expected=16 if a and not a&0xc000 else 17 if b and not b&0xc000 else 18)
        run('enemy_commands',rolls=[224]*sum(not s&0xf078 for s in (a,b,1)))
        check(get(slot(16)+21,1)==(0xee if a&0xf078 else 10 if a&4 else 7))
    # Verify every possible byte for the injury example and the shared cooldown.
    for i in range(16,24):state(i,0)
    for injured,v in product((0,1),range(256)):
        state(16,id=113,hp=100-50*injured)
        run('enemy_commands',rolls=[v])
        want=7 if 160<=v<224 or (v>=224 and injured) else 10
        check(get(slot(16)+21,1)==want)
        if want==7:check(get(slot(16)+102,1)==(42 if v>=224 else 28))
    for k,enabled in product(range(3),(0,1)):
        state(16,id=247);put(BASE+0x1251d0,k);flag(248,enabled)
        run('enemy_commands',rolls=[192])
        check(get(slot(16)+21,1)==(11 if enabled or k==0 else 10))
        check(get(BASE+0x1251d0)==(k if enabled else (k+1)%3))
    flag(248,0)
    print('PASS  All 25 action rows, 294 records, support targets and skill 117',flush=True)
    for g,split in [(0,0),(0,1),(1,1)]:
        put(WORK+0x9e,g);put(WORK+6,split)
        start=16+g*4
        run('group_base',expected=start)
        for active in range(16,25):
            for i in range(16,24):state(i,int(i==active))
            run('first_active',expected=active if start<=active<start+(4 if split else 8) else start)
        for channel in (0,1):
            put(WORK+0x9c,channel)
            addr=WORK+0xa4+2*g+4*channel
            for score in range(32):
                put(addr,score)
                run('score_b' if channel else 'score_a',expected=score)
                for d in (-35,-2,0,2,10,40):
                    for name in ('change_b' if channel else 'change_a','change_selected'):
                        put(addr,score);run(name,d)
                        check(get(addr)==max(0,min(31,score+d)))
                for mode,v in product(range(3),range(8)):
                    ctx(mode);put(addr,score)
                    run('gate_b' if channel else 'gate_a',CTX,rolls=[v])
                    threshold=((7,13,16) if channel else (6,10,14))[mode]+v%(8 if mode==2 else 4)
                    jumped(3 if score<threshold+channel else None)
    put(WORK+0x9e,0);put(WORK+6,0)
    for i in range(24):state(i,0)
    state(0);state(16)
    for val in range(13):
        put(WORK+0xa0,val*16+3);run('talk_resource',expected=38+val%5 if val<10 else 43)
    bands=(0,0x6fff,0x7000,0x8fff,0x9000,65535)
    def band(n):return int(n>=0x7000)+int(n>=0x9000)
    for a,b in product(bands,repeat=2):
        put(slot(0)+98,a);put(slot(16)+98,b)
        run('alignment_band',0,expected=band(a))
        ok=abs(band(a)-band(b))<2
        run('compatible',0,16,expected=int(ok))
        for lvl,profile in product((1,2,3),(0,0x42,0x51,0xb0)):
            ctx();put(WORK+0xa0,profile);put(slot(0)+30,lvl,1)
            run('opening',CTX)
            check(get(WORK+0xa0)==profile+80*int((lvl<2 or not ok) and profile<80))
            jumped(None)
    for id,cls in product((113,255,256,270),(1,10,11,21)):
        state(16,id=id);put(slot(16)+18,cls)
        ctx();run('opening',CTX);jumped(2 if id>=256 or cls<11 else None)
        for lvl,mode in product((1,2,3,7,8,9,99),range(5)):
            ctx(mode);put(slot(16)+30,2,1);put(slot(0)+30,lvl,1)
            run('level_branch',CTX)
            jumped(3 if (lvl<2,lvl<2,lvl<8,cls==21,False)[mode] else None)
    state(16)
    for match,phase,lock in product((-1,4,9,15),range(16),(0,1)):
        for i in range(4,16):state(i,int(i==match))
        run('find_in_roster',113,expected=match)
        put(PARTY+0x128e,phase*16);flag(251,lock)
        ctx();put(slot(0)+98,20);put(slot(1)+98,900)
        run('roster_branch',CTX)
        jumped(3 if match>=0 else None)
        check(get(slot(0)+98)==(0 if match>=0 and not lock else 20))
    for m,v in product(range(6),range(256)):
        ctx(m);run('chance_branch',CTX,rolls=[v])
        jumped(3 if v<(128>>m) else None)
    for n,split,mode,cond in product(range(9),(0,1),range(3),(0,1,0x70)):
        for i in range(16,24):state(i,int(i<16+n))
        state(1,int(cond!=1),cond)
        put(WORK+6,split);ctx(mode)
        run('formation_branch',CTX)
        jumped(3 if (bool(cond),n>=(4 if split else 8),n==1)[mode] else None)
    print('PASS  Two group scores, level, alignment, roster and script branches',flush=True)
    for k,v,twice in product((0,1,4,32,100),range(16),(0,1)):
        run('gift_amount',k,rolls=[v],expected=max(1,10*k+v))
        flag(234,twice)
        run('request_amount',k,rolls=[v],expected=(k*(4+v%4)+1)*(1+twice))
        check(get(PARTY+0xe08+234//8,1)&4==0)
    def inventory(item,count):
        put(PARTY+0xc08,item,1);put(PARTY+0xc09,count,1)
    state(16,id=113)
    for family in (3,4):
        for row in range(13):
            cls=next(i for i in range(40) if get(BASE+0xaca1c+i,1)==row)
            put(slot(16)+18,cls)
            weights=[get(BASE+(0xa998c if family==3 else 0xa99c8)+5*(row-1)+j,1) for j in range(5)]
            for v in sorted({0,255,*[t for x in weights for t in (x,min(255,x+1))]}):
                if not row:
                    run('receive_gift' if family==3 else 'choose_request')
                    check(get(STORE+26)==get(STORE+28)==65535)
                    continue
                k=column(weights,v)
                if family==3:
                    for count in (0,98,99):
                        inventory([178,178,178,230,180][k],count)
                        put(PARTY+0xba0,0,4);put(PARTY+0xba4,0,4)
                        money=k<2 or count==99
                        run('receive_gift',rolls=[v,15] if money else [v])
                        want=k if k<2 or count!=99 else int(k==3)
                        check(get(STORE+26)==want)
                        if money:check(get(STORE+28)==(95 if want else 175))
                        else:check(get(PARTY+0xc09,1)==count+1)
                else:
                    run('choose_request',rolls=[v,15] if k in (0,1,3) else [v])
                    check(get(STORE+26)==(5 if k==3 else k) and get(STORE+28)==[113,57,0,3,0][k])
    for k,n,channel,ok in product(range(7),range(12),(0,1),(0,1)):
        ctx();put(WORK+0x9c,channel)
        put(WORK+0xa4,10);put(WORK+0xa8,10)
        put(STORE+26,k);put(STORE+28,n)
        put(PARTY+0xba0,20*ok,4);put(PARTY+0xba4,20*ok,4)
        inventory(178 if k==2 else 228+n if k==5 else 180,ok)
        run('pay_request',CTX)
        paid=k<6 and (ok or (k<2 and n==0))
        jumped(2 if k<6 and not paid else None)
        gain=(2,2,3,5,5,get(BASE+0xad390+n,1),0)[k] if paid else 0
        check(get(WORK+0xa4+4*channel)==10+gain)
        if paid and k<2:check(get(PARTY+0xba0+4*k,4)==20*ok-n)
        if paid and k>=2:check(get(PARTY+0xc09,1)==0)
    for result,extra,a in product(range(-1,11),(0,1),(0,1,2,31)):
        put(WORK+0xa4,a);put(WORK+0xa8,a)
        flag(233,extra);flag(228,1)
        run('finish_talk',result)
        code=2 if extra and result in (1,2) else result
        check(get(WORK+0xa2)==code&65535)
        for i in (1,2):check(get(WORK+0xa0+i*4)==max(0,a-2*(code==i)))
    check(len(counts)==len(INDEX))
    for a,_,name,_ in INDEX:print(f'{BASE+a:08X} {name:20} {counts[name]:6} cases')
    print(f'PASS  {sum(counts.values()):,} paired cases across {len(INDEX)} routines. Controlled draws and inventory extra.')
    print('Behavioral reconstructions only. No byte-match credit claimed.')
if __name__=='__main__':verify(*load(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT,'en-v1.1'))
