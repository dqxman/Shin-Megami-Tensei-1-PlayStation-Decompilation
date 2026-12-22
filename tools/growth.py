"""Build the progress planner and the one-based EXP table from verified discs."""
from pathlib import Path
import csv,struct,json,argparse
import function_map as fm
import shops
from glossary import SKILLS,DEMONS
from verify import DEFAULT,load
from growth_index import INDEX,COMMON

def extract(exe):
    m=bytes(65536)+exe[2048:]
    floors=list(struct.unpack_from('<99I',m,0xaca78))
    if floors!=[5*(i**3-i)//3 for i in range(1,100)]:raise ValueError('Unexpected EXP table')
    spells=[]
    for i in range(4):
        p=struct.unpack_from('<I',m,0xacc54+i*4)[0]-0x80000000
        spells.append([SKILLS[j] for j in m[p:p+m[0xb72bc+i]]])
    enemies=[]
    for i in range(294):
        a=0xa5edc+26*i
        enemies.append(dict(id=i,name=DEMONS[i],lv=m[a+6],code=m[a+21]>>4))
    return dict(floors=floors,spells=spells,enemies=enemies)
def compare(en,jp):
    shops.compare(en,jp)
    # Two calls to the same message function point at different text.
    references={0x11ac3c:(0x3c058013,0x3c05800b),0x11ac44:(0x24a5fb85,0x24a5dac8),
                0x11b08c:(0x3c058013,0x3c05800b),0x11b094:(0x24a5fb6c,0x24a5dad8)}
    differences={}
    for a,b in [(a,b) for a,b,_,_ in INDEX+COMMON]+[(0xaca78,0xacc64),(0xb72b4,0xb72c0),
       (0x11789c,0x1178cc),(0x43850,0x43c60),(0x11b00c,0x11b124)]:
        ov=a>=0x117790
        off=a-0x117790 if ov else a-0xf800
        r=en[int(ov)][off:off+b-a]
        t=jp[int(ov)][off:off+b-a]
        if len(r)!=b-a or len(t)!=b-a:raise ValueError('Short read')
        for j in range(0,b-a,4):
            if r[j:j+4]!=t[j:j+4]:
                differences[a+j]=tuple(struct.unpack_from('<I',v,j)[0] for v in (r,t))
    if differences!=references:raise ValueError(differences)
    print('Two supporting message calls use different text pointers (four instructions).')
    if extract(en[0])!=extract(jp[0]):raise ValueError('Growth data differs')
    print('PASS all 29 growth ranges, EXP table, spell lists and reward inputs agree.')

def build(exe,data):
    for a,_,n,note in INDEX:
        fm.ANCHORS.setdefault('OV0' if a>=0x117790 else 'Main',{})[a+0x80000000]=('Progression',n.replace('_',' ').capitalize(),a+0x80000000,note)
    shops.build(exe,data)
    db=extract(exe)
    with (fm.OUT/'SMT1-Level-Table.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['Level','Minimum total EXP','EXP to next level from minimum','Next threshold','Last total at this level','PSX address'])
        for i,x in enumerate(db['floors']):
            nxt=db['floors'][i+1] if i<98 else None
            w.writerow([i+1,x,nxt-x if nxt else '',nxt,nxt-1 if nxt else 9999999,f'0x{0x800aca78+4*i:08X}'])
    html=(fm.OUT/'SMT1-Shop-Lab.html').read_text(encoding='utf-8')
    panel=(fm.ROOT/'tools/panels/growth_panel.html').read_text(encoding='utf-8-sig')
    logic=(fm.ROOT/'tools/panels/growth_logic.js').read_text(encoding='utf-8-sig')
    extra=panel.replace('/*LOGIC*/',logic).replace('/*GROWTH*/null',json.dumps(db,ensure_ascii=True).replace('<',r'\u003c'))
    edits=[
        ('PSX shops and inventory','PSX character progression'),
        ('<button id="shopBtn" aria-pressed="true">','<button id="xpBtn" aria-pressed="true">Level up</button><button id="shopBtn" aria-pressed="false">'),
        ('<div id="shop">',extra+'\n<div id="shop" hidden>'),
        ('function view(show){',"""function view(show){
  by('xp').hidden=true;by('xpBtn').setAttribute('aria-pressed',false);"""),
        ("by('shopBtn').onclick","""by('xpBtn').onclick=()=>{
  view(false);by('lab').hidden=true;by('homeBtn').setAttribute('aria-pressed',false);
  by('xp').hidden=false;by('xpBtn').setAttribute('aria-pressed',true);
  refreshGrowth();
 };
 by('shopBtn').onclick"""),
        ('return {items,can, get bag()',"""return {items,can,
   profile(){return {role:mode,level:+el('Level').value,base:inputs.map(x=>+x.value),eq:eq.slice(),back:+el('Row').value}},
   grow(lv,points){el('Level').value=lv;inputs.forEach((x,i)=>x.value=points[i]);put('Message','Applied from Level up.');render()},
   get bag()"""),
        ('const refreshShop=connectShops(connectInventory());','const sharedBag=connectInventory(),refreshShop=connectShops(sharedBag),refreshGrowth=connectGrowth(sharedBag);')]
    for a,b in edits:
        if html.count(a)!=1:raise ValueError('Template changed '+a)
        html=html.replace(a,b)
    (fm.OUT/'SMT1-Progression-Lab.html').write_text(html,encoding='utf-8')
    print('Built SMT1-Progression-Lab.html and SMT1-Level-Table.csv')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    cli.add_argument('--compare',action='store_true')
    opt=cli.parse_args()
    en=load(opt.root,'en-v1.1')
    if opt.compare:compare(en,load(opt.root,'jp'))
    build(*en)
