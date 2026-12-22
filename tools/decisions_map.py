"""Add interactive AI and Talk examples to the local combat page."""
import argparse,json,re
from pathlib import Path
import combat_map as combat
import battle_map as b
from verify import DEFAULT,load
from decisions_index import INDEX

TABLES=[(0xa9554,0xa9554+118*6,'skill parameters'),(0xa98a0,0xa9904,'AI rows'),
        (0xa998c,0xa9a2c,'exchange rows and descriptors'),(0xaca1c,0xaca44,'class mapping'),
        (0xad244,0xad251,'script resources'),(0xad374,0xad37a,'chance thresholds'),
        (0xad390,0xad39c,'item effects')]
def compare(en,jp):
    combat.compare(en,jp)
    for a,end,label in [(a,e,n) for a,e,n,_ in INDEX]+TABLES:
        code=b.region(*en,a,end)
        if len(code)!=end-a or code!=b.region(*jp,a,end):raise ValueError('Different or missing span '+label)
    print('PASS  All 34 AI and Talk ranges and seven table ranges identical across EN and JP.')

def build(exe,data):
    original=b.ADDITIONAL[:]
    try:
        b.ADDITIONAL.extend((a,a,n.replace('_',' ').capitalize(),t+' Paired C tests passed on English v1.1.') for a,_,n,t in INDEX)
        combat.build(exe,data)
    finally:
        b.ADDITIONAL[:]=original
    def table(addr,count,width):
        src=b.region(exe,data,addr,addr+count*width)
        if len(src)!=count*width:raise ValueError('Truncated table')
        return [list(src[i:i+width]) for i in range(0,len(src),width)]
    classes=table(0xaca1c,1,40)[0]
    rows=table(0xa98a0,25,4)
    requests=table(0xa99c8,12,5)
    gifts=table(0xa998c,12,5)
    types=[r[2] for r in table(0xa9554,118,6)]
    entries=[[r[6],r[0],r[17],r[18:21],classes[r[0]],r[22],r[25]] for r in table(0xa5edc,294,26)]
    if any(255 not in r for r in rows+requests+gifts):raise ValueError('Incomplete thresholds')
    lab=(b.ROOT/'tools/panels/decisions_panel.html').read_text(encoding='utf-8-sig')
    lab=lab.replace('/*DECISIONS*/null',json.dumps([entries,rows,types,requests,gifts,table(0xad390,1,12)[0]],separators=(',',':')))
    html=(b.OUT/'SMT1-Combat-Lab.html').read_text(encoding='utf-8')
    for old,new in [
        ('PSX combat lab','PSX enemy AI and Talk'),
        (':is(#lab,#combat)',':is(#lab,#combat,#ai)'),
        ('<button id="combatBtn" aria-pressed="true">','<button id="aiBtn" aria-pressed="true">Enemy AI &amp; Talk</button><button id="combatBtn" aria-pressed="false">'),
        ('<div id="combat">',lab+'\n<div id="combat" hidden>'),
        ('function view(show){',"""function view(show){
  by('ai').hidden=true;by('aiBtn').setAttribute('aria-pressed',false);"""),
        ("by('combatBtn').onclick", """by('aiBtn').onclick=()=>{
  view(false);by('lab').hidden=true;by('homeBtn').setAttribute('aria-pressed',false);
  by('ai').hidden=false;by('aiBtn').setAttribute('aria-pressed',true);
 };
 by('combatBtn').onclick""")]:
        if old not in html:raise ValueError('Template changed '+old)
        html=html.replace(old,new)
    functions=json.JSONDecoder().raw_decode(html.split('const [all,modules,refs,total]=')[1])[0][0]
    links=set(re.findall('data-pc="([A-F0-9]{8})"',html))|{'801230B0'}
    if links-{r[1] for r in functions if r[3]=='Battle'}:raise ValueError('Unresolved address')
    path=b.OUT/'SMT1-Enemy-AI-and-Talk.html'
    path.write_text(html,encoding='utf-8')
    print('Ready.',len(links),'address links verified.',path.name)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    cli.add_argument('--compare',action='store_true')
    opts=cli.parse_args()
    en=load(opts.root,'en-v1.1')
    if opts.compare:compare(en,load(opts.root,'jp'))
    build(*en)
