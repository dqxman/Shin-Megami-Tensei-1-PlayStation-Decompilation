"""Compare PS1 OV2 previews to the relocated C build. No save file required."""
from pathlib import Path
from itertools import combinations,product
from random import Random
import argparse,json
from verify import DEFAULT,load
from dispatch_test import compile_one,BUILD
from fusion_index import INDEX,COMMON,script
from battle_cpu import Machine,BASE,GP,MASK
CTX,EVENTS,MIX=0x80140000,0x80150000,0x80160000
FLAGS=[28,71,119,197,201,202,208]

class Overlay(Machine):
    def __init__(self,exe,data,code):
        super().__init__(exe,data,code,INDEX,COMMON)
        self.m[0x117790:0x11ff90]=data[0x18000:0x20800]
        if not code:
            for a,end,n,_ in INDEX:
                for pc in range(a,end,4):self.code[BASE+pc]=self.get(BASE+pc)
        self.put(GP+0x650,EVENTS)
        self.put(BASE+0x11f7b8,CTX)
        self.bits=-1
    def setup(self,ids,bits,roll):
        self.put(CTX,len(ids))
        if bits!=self.bits:
            for i,f in enumerate(FLAGS):
                a=EVENTS+0xe08+f//8
                self.put(a,(self.get(a,1)&~(1<<(f%8)))|(((bits>>i)&1)<<(f%8)),1)
            self.bits=bits
        self.draw=roll
        for i in range(5):self.put(MIX+4*i,ids[i] if i<len(ids) else -1)
    def external(self,pc,r):
        if pc!=BASE+0x9c80c:raise ValueError(f'Unexpected dependency {pc:x}')
        x=self.draw if not self.log else 113
        self.log.append(x)
        return x

def cases(quick):
    rng=Random(1729)
    for ids in [(72,53),(35,36,37),(236,237,238),(237,238,239),(139,308),(113,308),(113,111),(113,62),(66,62,113),(113,98,111),(113,112,66),(0,12),(111,245),(32,113),(33,34,35),(63,62,69)]:
        for bits in [0,127]:yield ids,bits,98
    for ids in combinations(range(62,70),3):yield ids,127,98
    for i in [175,179]:
        for j,k in product(range(32),[41,113,150]):yield (i,k),0,j
    for _ in range(100 if quick else 2500):
        yield tuple(rng.sample(range(247),3)),rng.randrange(128),rng.randrange(256)
    if quick:return
    for i,j in combinations([*range(255),308],2):yield (i,j),0,0
    for i,j in combinations(range(247),2):
        if i in [32,33,34,139] or j in [32,33,34,139]:yield (j,i),127,31
    for ids in combinations(range(62,70),2):
        for x in [6,18,40,75,100,148,190,208]:yield (*ids,x),127,113

def verify(exe,data,quick):
    if (Path(__file__).resolve().parents[1] / 'linker' / 'fusion.ld').read_text()!=script():raise ValueError('Stale linker script')
    code=compile_one('fusion',0x80300000)
    orig,new=[Overlay(exe,data,obj) for obj in [None,code]]
    direct=0
    def run(name,args,ids=(113,111,66),bits=0,roll=98,void=False):
        out=[]
        for cpu in [orig,new]:
            cpu.setup(ids,bits,roll)
            if name=='classify':cpu.put(MIX+16,62)
            val,log,changes=cpu.run(name,*args)
            out.append((None if void else val,log,changes))
        if out[0]!=out[1]:raise AssertionError((name,args,ids,bits,roll,out))
        return out[0]
    for name,args in [('alignment_band',(100,)),('find_level',(100,14,0)),('strict',(101,14)),('capped',(101,14)),
            ('recipe',(2,BASE+0x117bd0,MIX)),('recipe_two',(MIX,)),('recipe_three',(MIX,)),('has_pascal',(MIX,5)),
            ('all_undead',(MIX,)),('high_group',(MIX,)),('group_check',(MIX,)),('is_element',(62,)),
            ('element_pair',(62,63)),('shift_amount',(62,113)),('partners',(62,66)),('shift',(113,1)),
            ('repeats',(MIX,3)),('inputs_allowed',(MIX,2)),('output_allowed',(32,)),('table',(4,))]:
        run(name,args);direct+=1
    for name,ids in [('pair',(72,53)),('triple',(100,110,140)),('family',(113,98)),('dark',(190,220)),
             ('ordinary_three',(100,110,140)),('one_element',(62,111,113)),('two_elements',(62,66,113)),
             ('three_elements',(66,67,68)),('order_three',(100,113,110)),('reject',(113,111)),
             ('cerberus',(308,113)),('slime',(72,53))]:
        run(name,(MIX,),ids,void=True);direct+=1
    for name,args in [('human',(23,MIX)),('classify',(3,MIX)),('swap_ids',(MIX,0,1))]:
        run(name,args,(175,113,111),void=True);direct+=1
    rows=[]
    for ids,bits,roll in cases(quick):
        args=(*ids,*([] if len(ids)==3 else [-1]),MIX)
        try:packed,log,_=run('preview',args,ids,bits,roll)
        except Exception:
            print('Case',ids,bits,roll);raise
        rows.append([*args[:3],bits,roll,orig.get(MIX+16),packed,len(log)])
        if len(rows)%5000==0:print('Checked',len(rows),flush=True)
    for i,expected in [(0,12),(2,255),(3,34),(4,245),(6,236),(8,245),(10,139)]:
        if rows[i][5]!=expected:raise ValueError(rows[i])
    name='fusion-quick.json' if quick else 'fusion-verified.json'
    (BUILD/name).write_text(json.dumps(rows,separators=(',',':')))
    exact=[n for i,(a,e,n,_) in enumerate(INDEX) if code[0x80300000+4096*i]==orig.m[a:e]]
    print('Identical relocated sections:',exact)
    print(f'PASS  {len(rows)} previews and {direct} direct calls across {len(INDEX)} routines.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    p.add_argument('--quick',action='store_true')
    opts=p.parse_args()
    verify(*load(opts.root,'en-v1.1'),opts.quick)
