"""Build the portable inventory lab and a spreadsheet-friendly item table."""
import argparse,csv,json,struct
from pathlib import Path
from verify import DEFAULT,load
import fusion
import function_map as fm
from glossary import COLUMNS,SKILLS
from inventory_index import INDEX,COMMON
from item_names import NAMES,label

TYPES=['Sword','Gun','Ammo','Helmet','Body armor','Gloves','Boots','Usable','Gem','Event']
SLOTS=[0,1,6,2,3,4,5,-1,-1,-1]
WEAR={128:'Male',64:'Female',192:'Either'}
ALIGN={1:'Law',2:'Neutral',4:'Chaos',7:'Any'}
STAT=['Strength','Intelligence','Magic','Vitality','Agility','Luck']
EFFECTS={
 178:'Restores one quarter of maximum HP, rounded down, up to the HP cap.',
 180:'Fills the target’s HP to its maximum.',
 188:'Adds up to 5 MP to each eligible member in the six formation slots.'}
NOTES={176:'Small HP recovery',177:'Medium HP recovery',179:'Can exceed normal HP',181:'Variable HP and MP recovery',
 182:'Cures poison',183:'Cures paralysis',184:'Cures petrification',185:'Restores HP and MP and clears many ailments',
 186:'Revival from dying',187:'Revival from dead or dying',199:'Force damage and poison',208:'Almighty damage',210:'Force damage and poison',
 212:'Law recovery effect',213:'Chaos recovery effect',214:'Reflects one magical attack',218:'May drive enemies away',
 219:'Protection against energy drain',220:'Law survival effect',221:'Floor damage protection',222:'Death magic protection',
 224:'Damage zone protection until the next full moon',225:'Demon sealing effect',226:'Random HP change',227:'Chaos survival effect'}
NOTES.update({189+i:'Raises '+s+' by 1 and restores HP' for i,s in enumerate(STAT)})
def unpack(b):return [v for x in b for v in (x>>4,x&15)]
def extract(exe,data):
    mem=bytes(65536)+exe[2048:]
    items=[]
    for i,n in enumerate(NAMES):
        k=sum(i>=v for v in [64,80,96,120,144,160,176,228,240])
        addr=0xa86b4+12*i if i<176 else 0xa8ef4+4*(i-176)
        p=mem[addr:addr+(12 if i<176 else 4)]
        buy,sell=struct.unpack_from('<HH',mem,0xa82b4+4*i)
        x=dict(id=i,name=n,jp=label(mem,i),type=TYPES[k],slot=SLOTS[k],addr=f'{0x80000000+addr:08X}',
            buy=buy,sell=sell,raw=p.hex(' ').upper(),note='',source='')
        if i<176:
            x.update(sex=WEAR[p[0]&240],align=ALIGN[p[0]&15],bonus=unpack(p[4:7]),
                power=p[1],aim=p[2],flags=int.from_bytes(p[8:10],'little'))
            if x['flags'] and k==2:
                status={0x100:'Curse',0x800:'Poison',0x40:'Sleep',0x80:'Charm',0x2000:'Stone',4:'Silence',0x20:'Bind',1:'Happy'}
                x.update(note=status[x['flags']],source='Ammo status label')
            if i>=96:
                row=36+p[3];a=0xa9034+8*row
                x.update(row=row,aff=unpack(mem[a:a+8]))
            else:
                x.update(pattern=p[3],column=COLUMNS[p[11]] if k!=1 else "")
                if i<80 and p[3]<15:
                    a=0xa9904+9*p[3]
                    x['hits']=sorted({next(j for j,v in enumerate(mem[a:a+9]) if v and v>=t) for t in range(256)})
        elif i<228:
            code=p[2]
            x.update(code=code,target=p[3],use={64:'Field',128:'Battle',192:'Field and battle'}[p[0]&240])
            if code>=128:x['handler']=f"{struct.unpack_from('<I',mem,0xace04+4*(code-128))[0]:08X}"
            if i in EFFECTS:x.update(note=EFFECTS[i],source='Tested routine')
            elif i in NOTES:x.update(note=NOTES[i],source='Guide summary')
            elif code<len(SKILLS):x.update(note=SKILLS[code],source='Linked skill')
        elif i<240:x.update(note=NAMES[mem[0xaca10+i-228]],source='Related item lookup')
        items.append(x)
    return dict(items=items,cols=COLUMNS,stats=STAT,types=TYPES)
def compare(en,jp):
    fusion.compare(en,jp)
    for a,b,n,_ in INDEX+COMMON:
        idx=int(a>=0x117790)
        off=a-0x117790+0xe000 if idx else a-0xf800
        r=en[idx][off:off+b-a]
        if len(r)!=b-a or r!=jp[idx][off:off+b-a]:raise ValueError('Different code '+n)
    for a,b in [(0x113bc,0x11438),(0x11468,0x114a4),(0xa43f8,0xa55a8),(0xa82b4,0xa9034),
                (0xa9154,0xa91d4),(0xac9f0,0xaca1c),(0xace04,0xace6c),(0xb72c0,0xb72c4)]:
        if en[0][a-0xf800:b-0xf800]!=jp[0][a-0xf800:b-0xf800]:raise ValueError(hex(a))
    if extract(*en)!=extract(*jp):raise ValueError('Different inventory')
    print('PASS  51 routines and decoded inventory tables agree across both discs.')
def export(db):
    keys='id name jp type slot sex align power aim pattern column row flags use code target handler note source addr raw'.split()
    with (fm.OUT/'SMT1-Items.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(keys+['Buy 236 off','Sell 236 off','Buy 236 on','Sell 236 on']+STAT+COLUMNS)
        for x in db['items']:
            w.writerow([x.get(k,'') for k in keys]+[x[n]*m for m in (100,10) for n in ('buy','sell')]+x.get('bonus',['']*6)+x.get('aff',['']*16))
def build(exe,data):
    for a,_,n,note in INDEX:
        fm.ANCHORS.setdefault('OV1' if a>=0x117790 else 'Main',{})[a+0x80000000]=('Inventory',n.replace('_',' ').capitalize(),a+0x80000000,note)
    fusion.build(exe,data)
    db=extract(exe,data);export(db)
    panel=(fm.ROOT/'tools/panels/inventory_panel.html').read_text(encoding='utf-8-sig')
    logic=(fm.ROOT/'tools/panels/inventory_logic.js').read_text(encoding='utf-8-sig')
    html=(fm.OUT/'SMT1-Fusion-Lab.html').read_text(encoding='utf-8')
    text=json.dumps(db,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    extra=panel.replace('/*LOGIC*/',logic).replace('/*ITEMS*/null',text)
    for a,b in [('PSX fusion lab','PSX inventory and equipment'),
        ('<button id="fusionBtn" aria-pressed="true">','<button id="invBtn" aria-pressed="true">Inventory</button><button id="fusionBtn" aria-pressed="false">'),
        ('<div id="fusion">',extra+'\n<div id="fusion" hidden>'),
        ('function view(show){',"""function view(show){
  by('inv').hidden=true;by('invBtn').setAttribute('aria-pressed',false);"""),
        ("by('fusionBtn').onclick","""by('invBtn').onclick=()=>{
  view(false);by('lab').hidden=true;by('homeBtn').setAttribute('aria-pressed',false);
  by('inv').hidden=false;by('invBtn').setAttribute('aria-pressed',true);
 };
 by('fusionBtn').onclick"""),
        ('connectFusion();','connectFusion();\nconnectInventory();')]:
        if html.count(a)!=1:raise ValueError('Template changed '+a)
        html=html.replace(a,b)
    (fm.OUT/'SMT1-Inventory-Lab.html').write_text(html,encoding='utf-8')
    print('Ready. SMT1-Inventory-Lab.html and SMT1-Items.csv')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    cli.add_argument('--compare',action='store_true')
    opt=cli.parse_args()
    en=load(opt.root,'en-v1.1')
    if opt.compare:compare(en,load(opt.root,'jp'))
    build(*en)
