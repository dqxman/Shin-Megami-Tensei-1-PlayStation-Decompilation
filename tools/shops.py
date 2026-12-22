"""Build the shop lab from the verified local input. No game data is written to source."""
from pathlib import Path
import json,csv,struct,argparse
from verify import load,DEFAULT
import inventory as inv
import function_map as fm
from shop_index import INDEX,COMMON

def read_lists(exe):
    mem=bytes(65536)+exe[2048:]
    result=[]
    for i in range(40):
        addr=struct.unpack_from('<I',mem,0xa8214+4*i)[0]
        a=addr-0x80000000
        if not 0xa809c<=a<0xa8214:raise ValueError('Bad stock pointer')
        end=a+2+mem[a]
        if end>0xa8214:raise ValueError('Bad length')
        ids=list(mem[a+1:end])
        if not all(0<=x<228 for x in ids):raise ValueError('Non-merchandise ID')
        result.append(dict(id=i,addr=f'{addr:08X}',ids=ids,
            duplicate=next((s['id'] for s in result if s['ids']==ids),None)))
    return result

# Extra spans supply evidence for inlined logic outside the reconstructed functions.
SUPPORT=[(0x11c004,0x11c110),(0x120a4c,0x120b5c),(0x120c90,0x120d84),
         (0x12231c,0x1223bc),(0x12271c,0x122788),(0x122e7c,0x122f38),
         (0x123404,0x12345c),(0x123684,0x1236b4),(0xa809c,0xa86b4)]
def compare(en,jp):
    inv.compare(en,jp)
    for a,b in [(a,b) for a,b,_,_ in INDEX+COMMON]+SUPPORT:
        ov=a>=0x117790
        off=a-0x117790+0x22000 if ov else a-0xf800
        r=en[int(ov)][off:off+b-a]
        if len(r)!=b-a or r!=jp[int(ov)][off:off+b-a]:
            raise ValueError(f'Different span {a:x} to {b:x}')
    if read_lists(en[0])!=read_lists(jp[0]):raise ValueError('Stock differs')
    print('PASS all 26 shop functions, supporting spans and all 40 stock lists agree.')

def build(exe,data):
    for a,_,n,note in INDEX:
        fm.ANCHORS.setdefault('OV4' if a>=0x117790 else 'Main',{})[a+0x80000000]=('Shops',n.replace('_',' ').capitalize(),a+0x80000000,note)
    inv.build(exe,data)
    items=inv.extract(exe,data)['items']
    lists=read_lists(exe)
    with (fm.OUT/'SMT1-Shop-Stock.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['List ID','Same as','Record','Position','Item ID','English label','Japanese','Category','Buy 236 off','Sell 236 off','Buy 236 on','Sell 236 on'])
        for s in lists:
            for pos,i in enumerate(s['ids'],1):
                x=items[i]
                w.writerow([s['id'],s['duplicate'],s['addr'],pos,i,x['name'],x['jp'],x['type']]+[x[n]*m for m in (100,10) for n in ('buy','sell')])
    html=(fm.OUT/'SMT1-Inventory-Lab.html').read_text(encoding='utf-8')
    panel=(fm.ROOT/'tools/panels/shops_panel.html').read_text(encoding='utf-8-sig')
    logic=(fm.ROOT/'tools/panels/shops_logic.js').read_text(encoding='utf-8-sig')
    extra=panel.replace('/*LOGIC*/',logic).replace('/*STOCK*/null',json.dumps(lists))
    edits=[
        ('PSX inventory and equipment','PSX shops and inventory'),
        ('<button id="invBtn" aria-pressed="true">','<button id="shopBtn" aria-pressed="true">Shops</button><button id="invBtn" aria-pressed="false">'),
        ('<div id="inv">',extra+'\n<div id="inv" hidden>'),
        ('function view(show){',"""function view(show){
  by('shop').hidden=true;by('shopBtn').setAttribute('aria-pressed',false);"""),
        ("by('invBtn').onclick","""by('shopBtn').onclick=()=>{
  view(false);by('lab').hidden=true;by('homeBtn').setAttribute('aria-pressed',false);
  by('shop').hidden=false;by('shopBtn').setAttribute('aria-pressed',true);
  refreshShop();
 };
 by('invBtn').onclick"""),
        (" demo('fire');\n}", """ demo('fire');
 return {items,can, get bag(){return bag},get eq(){return eq},
   get scale(){return +el('Price').value},set scale(v){el('Price').value=v},
   sync(){put('Notice','');put('Message','');render()},
   focus(id){clear();inspect(id)},reset(){demo('fire')}};
}"""),
        ('connectInventory();','const refreshShop=connectShops(connectInventory());')]
    for a,b in edits:
        if html.count(a)!=1:raise ValueError('Template changed '+a)
        html=html.replace(a,b)
    (fm.OUT/'SMT1-Shop-Lab.html').write_text(html,encoding='utf-8')
    print('Built SMT1-Shop-Lab.html and SMT1-Shop-Stock.csv')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    cli.add_argument('--compare',action='store_true')
    opt=cli.parse_args()
    en=load(opt.root,'en-v1.1')
    if opt.compare:compare(en,load(opt.root,'jp'))
    build(*en)
