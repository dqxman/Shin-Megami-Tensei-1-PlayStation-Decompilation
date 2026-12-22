"""Compare independently compiled shop functions against original PSX instructions."""
from collections import Counter
from pathlib import Path
import sys,json
from verify import DEFAULT,load
from dispatch_test import compile_one,BUILD
from battle_cpu import Machine,PARTY,BASE,MASK
from shop_index import INDEX,COMMON,script
import inventory

CTX,WINDOW,PANEL,MSG=0x80150000,0x80152000,0x80154000,0x80156000
CASH=PARTY+0xba0
CAP=999999
class Shop(Machine):
    # filter_owned scans up to 256 entries inside each of 256 iterations.
    step_limit=1500000
    def __init__(self,exe,data,compiled):
        super().__init__(exe,data,compiled,INDEX,COMMON)
        self.m[0x117790:0x124f90]=data[0x22000:0x2f800]
        if not compiled:
            for a,b,_,_ in INDEX:
                if a>=0x117790:
                    for i in range(a,b,4):self.code[BASE+i]=self.get(BASE+i)
        self.put(0x800b72b0,MSG)
    def external(self,pc,r):
        if pc==0x8009c6bc and r[5] in (6,20) and PARTY<=r[4]<PARTY+496:
            for a in range(r[4],r[4]+r[5]):
                self.put(a,0,1);self.dirty.add(a)
            return 0
        raise ValueError(f'Unexpected call {pc:x}')

def verify(exe,data):
    assert (Path(__file__).resolve().parents[1] / 'linker' / 'shops.ld').read_text()==script()
    code=compile_one('shops',0x80300000)
    cpu=[Shop(exe,data,c) for c in [None,code]]
    orig=cpu[0];checks=Counter()
    def put(a,x,n=4):
        for c in cpu:c.put(a,x,n)
    def run(n,*args,want=None):
        r=orig.run(n,*args)
        t=cpu[1].run(n,*args)
        if r!=t or want is not None and r[0]!=want&MASK:
            raise ValueError((n,args,want,str(r)[:230],str(t)[:230]))
        checks[n]+=1
        return r[0]
    items=inventory.extract(exe,data)['items']
    def bag(i,q):put(PARTY+0xc09+i*2,q,1)
    def state(i,q,amt):
        put(CTX+0x50,i);put(CTX+0x68,q);put(CASH,amt)
    def bal(i,q,amt):
        for c in cpu:
            assert c.get(CASH)==amt and c.get(PARTY+0xc09+i*2,1)==q
    for i in range(256):put(PARTY+0xc08+2*i,i,2)
    for i in range(4):
        put(PARTY+124*i+12,int(i==0),2)
        for j in range(7):put(PARTY+124*i+32+j*2,-1,2)
    put(PARTY+30,20,1)
    for j in range(6):put(PARTY+48+j,10,1)
    for j in range(6):put(PARTY+0xbf0+j*2,0 if j==0 else -1,2)
    for v in [0,1,999998,999999]:
        put(CASH,v);run('cash',want=v)
        for x in [0,1,v-1,v,v+1,1000000]:run('has_cash',x,want=v>=x)
    run('active_list',CTX,want=0)
    put(CTX+4,WINDOW);put(WINDOW+0x34,PANEL)
    run('active_list',CTX,want=0)
    put(WINDOW+0x2c,1,2);run('active_list',CTX,want=PANEL)
    for mode in [0,1,1,0,0,1,2]:
        run('set_mode',PANEL,mode,want=orig.get(PANEL+0x1ba,2)!=mode)
    stock=[]
    for i in range(40):
        p=run('stock',i,want=orig.get(BASE+0xa8214+4*i))
        ids=[orig.get(p+1+j,1) for j in range(orig.get(p,1)+1)]
        stock.append(ids);put(CTX+0x48,i)
        run('has_gear',i,want=any(j<176 for j in ids))
        run('special_list',CTX,want=i in [7,9,10,36,37,38,39])
        for j,x in enumerate(ids):
            put(CTX+0xd6c+j,x,1);put(PANEL+0x26,j,2)
            run('chosen',CTX,want=x)
    print('PASS stock pointers and item selection',len(stock),sum(map(len,stock)),flush=True)
    for i,x in enumerate(items):
        run('gear_mask',i,want=(1<<inventory.TYPES.index(x['type'])) if i<176 else 0)
        run('slot_for',i,want=max(x['slot'],0))
        if i<176:
            run('worn_lock',i,want=x['slot']!=6 and bool(x['flags']&256))
            for s in range(2):
                for a in range(3):
                    put(PARTY+18,s,2);put(PARTY+99,[0,128,255][a],1)
                    run('fits',i,0,want=x['sex'] in ('Either',['Male','Female'][s]) and x['align'] in ('Any',['Law','Neutral','Chaos'][a]))
    print('PASS equipment checks',flush=True)
    for i in [0,1,5,100,999999]:
        for j in [1,2,100,999,2000000]:run('ceiling',i,j,want=(i+j-1)//j)
    for i in [0,122,176,227,228,240]:bag(i,2)
    put(PARTY+34,64,2)
    run('filter_owned',0x67f,PANEL,want=5)
    assert list(orig.m[PANEL-BASE:PANEL-BASE+10])==[0,2,64,0,122,2,176,2,227,2]
    run('filter_owned',0x180,0,want=2)
    for i in [0,122,176,227,228,240]:bag(i,0)
    run('wearing_any',want=1);run('has_goods',want=1)
    bag(64,2);state(64,3,0)
    run('worn_needed',CTX,want=1);run('sell_limit',64,want=3)
    put(CTX+0x68,1);run('worn_needed',CTX,want=-1)
    for i,row in [(-1,0),(64,1),(-1,1)]:
        run('swap_slot',0,1,i,row,want=1)
        bal(64,3 if i==-1 else 2,0)
    bag(64,0);run('wearing_any',want=0);run('has_goods',want=0)
    print('PASS equipped copies, sell filter, transfers',flush=True)
    bag(1,1);bag(0,1)
    ids=sorted(set(sum(stock,[])))
    cases=[]
    for scale in (100,10):
        put(PARTY+0xe08+236//8,16 if scale==10 else 0,1)
        for i in range(228):
            x=items[i];buy=x['buy']*scale;sell=x['sell']*scale
            bag(i,7);state(i,3,0)
            put(CTX+0x34,2,2);put(CTX+0x24,0)
            limit=min(7,(CAP+sell-1)//sell)
            run('default_qty',CTX,want=limit)
            run('line_total',CTX,want=limit*sell)
            put(CTX+0x24,WINDOW);put(PANEL+0x1b8,3,2)
            run('quantity',PANEL,want=3);run('line_total',CTX,want=sell*3)
            run('set_quote',CTX,sell,want=1)
            assert orig.get(MSG)==sell*3 and orig.get(MSG+22,2)==i
            put(CTX+0x24,0);put(CTX+0x34,1,2)
            run('default_qty',CTX,want=1);run('line_total',CTX,want=buy)
            if i in ids:
                for money in {buy-1,buy,min(CAP,buy*3)}:
                    if money>CAP:continue
                    put(CASH,money)
                    for q in (1,3,99):
                        ok=run('affordable',i,q,want=money>=q*buy)
                        cases.append([i,scale,money,7,q,'buy',ok])
                if buy<=CAP:
                    q=min(3,CAP//buy);state(i,q,CAP)
                    run('commit_buy',CTX,want=1);bal(i,7+q,CAP-q*buy)
            bag(i,7)
            for money in [0,max(0,CAP-sell),CAP-1,CAP]:
                put(CASH,money)
                limit=run('sell_limit',i,want=min(7,(CAP-money+sell-1)//sell))
                cases.append([i,scale,money,7,0,'sell',limit])
            for money in [0,CAP-1]:
                q=min(7,(CAP-money+sell-1)//sell)
                state(i,q,money);bag(i,7)
                run('commit_sell',CTX,want=1);bal(i,7-q,min(CAP,money+q*sell))
            bag(i,int(i<2))
    bag(0,0);bag(1,0);bag(176,1);state(176,1,0);run('commit_sell',CTX,want=0)
    assert set(checks)=={x[2] for x in INDEX}
    (BUILD/'shops-verified.json').write_text(json.dumps([stock,cases]))
    exact=[n for i,(a,b,n,_) in enumerate(INDEX) if code[0x80300000+4096*i]==orig.m[a:b]]
    print('Identical relocated sections',exact)
    print(f'PASS {sum(checks.values()):,} paired checks across {len(checks)} functions.')
if __name__=='__main__':verify(*load(Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT,'en-v1.1'))
