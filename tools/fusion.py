"""Build a standalone fusion preview browser from verified local files."""
import argparse,json,struct
from pathlib import Path
from verify import DEFAULT,load
import compendium as book
import function_map as fm
from fusion_index import INDEX,COMMON

def tables(exe,data):
    entries,skills,columns,extra=book.extract(exe)
    def ov(addr,size):
        start=0x18000+addr-0x117790
        return data[start:start+size]
    def main(addr,size):return list(exe[addr-0xf800:addr-0xf800+size])
    def chunk(a,n):return list(ov(a,n))
    def gates(a,n):
        t=chunk(a,n)
        return dict(zip(t[::2],t[1::2]))
    def recipe(a,n):return list(struct.unpack('<'+'h'*n,ov(a,2*n)))
    addresses=struct.unpack('<7I',ov(0x117bf4,28))
    blocks=[chunk(addr-0x80000000,n) for addr,n in zip(addresses,[625,92,64,64,176,40,40])]
    if any(blocks[0][25*i+j]!=blocks[0][25*j+i] for i in range(25) for j in range(25)):
        raise ValueError('Matrix is asymmetric')
    starts=main(0xaca44,37)
    if starts[-1]!=255 or any(entries[i]['raceId']!=r for r in range(36) for i in range(starts[r],starts[r+1])):
        raise ValueError('Race intervals')
    units=[dict(id=x['id'],name=x['name'],jp=x['jp'],lv=x['level'],r=x['raceId'],band=x['alignmentByte']) for x in entries[:256]]
    units.append(dict(id=308,name='Pascal',jp=dict(extra)[308],lv=0,r=36,band=0))
    return dict(units=units,races=book.RACES,start=starts,group=main(0xaca1c,40),
        input=gates(0x117b74,30),output=gates(0x117b94,58),
        recipes=[recipe(0x117bd0,3),recipe(0x117bd8,4)],mates=chunk(0x11f35c,8),
        changes=struct.unpack('<4i',ov(0x117be4,16)),dark=chunk(0x117b2c,10),
        pool=chunk(0x117b38,52),human=[chunk(0x11f308,11),chunk(0x11f314,12)],t=blocks)

def compare(en,jp):
    book.compare(en,jp)
    for a,end,n,_ in INDEX+COMMON:
        off=a-0x117790+0x18000 if a>=0x117790 else a-0xf800
        i=int(a>=0x117790)
        if en[i][off:off+end-a]!=jp[i][off:off+end-a]:raise ValueError(n)
    if tables(*en)!=tables(*jp):raise ValueError('Fusion tables differ')
    print('PASS  36 OV2 ranges, nine dependencies and decoded fusion inputs match on both discs.')

def build(exe,data):
    fm.WINDOWS[3]=(*fm.WINDOWS[3][:3],'Demon fusion and result previews')
    anchors=fm.ANCHORS.setdefault('OV2',{})
    for a,_,name,note in INDEX:
        anchors[0x80000000+a]=('Fusion',name.replace('_',' ').capitalize(),0x80000000+a,note)
    book.build(exe,data)
    out=fm.OUT
    obj=tables(exe,data)
    text=json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    panel=(fm.ROOT/'tools/panels/fusion_panel.html').read_text(encoding='utf-8-sig')
    logic=(fm.ROOT/'tools/panels/fusion_logic.js').read_text(encoding='utf-8-sig')
    lab=panel.replace('/*FUSION_LOGIC*/',logic).replace('/*FUSION_DATA*/null',text)
    html=(out/'SMT1-Demon-Compendium.html').read_text(encoding='utf-8')
    for old,new in [
      ('PSX demon compendium','PSX fusion lab'),
      ('<button id="bookBtn" aria-pressed="true">','<button id="fusionBtn" aria-pressed="true">Fusion lab</button><button id="bookBtn" aria-pressed="false">'),
      ('<div id="book">',lab+'\n<div id="book" hidden>'),
      ('function view(show){',"""function view(show){
  by('fusion').hidden=true;by('fusionBtn').setAttribute('aria-pressed',false);"""),
      ("by('bookBtn').onclick", """by('fusionBtn').onclick=()=>{
  view(false);by('lab').hidden=true;by('homeBtn').setAttribute('aria-pressed',false);
  by('fusion').hidden=false;by('fusionBtn').setAttribute('aria-pressed',true);
 };
 by('bookBtn').onclick"""),
      ("connectBook();","connectBook();\nconnectFusion();")]:
        if html.count(old)!=1:raise ValueError('Template changed '+old)
        html=html.replace(old,new)
    path=out/'SMT1-Fusion-Lab.html'
    path.write_text(html,encoding='utf-8')
    print('Ready.',path.name)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    cli.add_argument('--compare',action='store_true')
    opt=cli.parse_args()
    en=load(opt.root,'en-v1.1')
    if opt.compare:compare(en,load(opt.root,'jp'))
    build(*en)
