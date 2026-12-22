"""English PS1 record browser, CSV exports and optional Japanese comparison."""
from pathlib import Path
import argparse,csv,json,re,struct
from collections import Counter
from verify import load,DEFAULT
from compendium_index import INDEX
from glossary import DEMONS,RACES,RACES_JP,SKILLS,COLUMNS,read_label
import decisions_map as decisions
import battle_map as b

def compare(en,jp):
    decisions.compare(en,jp)
    spans=[(a,end,n) for a,end,n,_ in INDEX]+[
        (0xa300c,0xa5edc,'resident labels and pointers'),(0xa5edc,0xa7cb8,'battle records'),
        (0xa9034,0xa91d4,'affinity rows'),(0xa9904,0xa998b,'hit count rows')]
    for a,end,n in spans:
        v=b.region(*en,a,end)
        if len(v)!=end-a or v!=b.region(*jp,a,end):raise ValueError('Different or missing '+n)
    print('PASS  27 routines, original label storage, battle data, affinity and hit tables identical across discs.')

def derive(level,s):
    strength,intel,magic,vit,agi,luck=s
    return [3*strength+(vit+2)//4+max(0,level-19),agi+(strength+2)//4,
            2*vit+(strength+2)//4+max(0,level//2-9),agi+(intel+4)//8,
            magic+(intel+4)//8,intel+(magic+4)//8]

def extract(exe):
    mem=bytes(0x10000)+exe[2048:]
    names=[read_label(mem,0xa3f20,i) for i in range(310)]
    names[255]='—'
    if any('[' in x for x in names):raise ValueError('Unknown demon glyph')
    skills=[]
    for i in range(118):
        flags,power,target,cost,effect=struct.unpack_from('<4BH',mem,0xa9554+i*6)
        jp=read_label(mem,0xa5b18,i)
        if '[' in jp:raise ValueError('Unknown skill glyph')
        skills.append(dict(id=i,name=SKILLS[i],jp=jp,aff=flags&15,cost=cost,power=power,target=target,effect=effect))
    def counts(addr,n):
        row=mem[addr:addr+n]
        return Counter(next(j for j,t in enumerate(row) if t and v<=t) for v in range(256))
    hist=[counts(0xa9904+9*j,9) for j in range(15)]+[{}]
    ai=[counts(0xa98a0+4*j,4) for j in range(25)]
    regions=[mem[a:a+16] for a in range(0xa91d4,0xa9554,16)]
    entries=[]
    for i in range(294):
        addr=0xa5edc+26*i
        r=mem[addr:addr+26]
        race=r[0]
        hp,mp=struct.unpack_from('<HH',r,2)
        stats=list(r[7:13])
        slots=list(r[18:21]) if i!=255 else []
        if race>=40 or r[15]>=52 or r[17]>=25 or any(x!=255 and x>=118 for x in slots):raise ValueError(i)
        affinities=[v for x in mem[0xa9034+8*r[15]:0xa903c+8*r[15]] for v in [x>>4,x&15]]
        entry=dict(id=i,name=DEMONS[i],jp=names[i],raceId=race,race=RACES[race],raceJP=RACES_JP[race],
            level=r[6],hp=hp,mp=mp,stats=stats,derived=derive(r[6],stats),
            alignment=['Law','Neutral','Chaos'][int(r[13]>=112)+int(r[13]>=144)],alignmentByte=r[13],
            row=r[15],aff=affinities,hits=hist[r[16]&15],pattern=r[17],weights=[ai[r[17]][k] for k in range(4)],
            skills=slots,areas=[[n,t.count(i)] for n,t in enumerate(regions) if i<256 and i in t],
            drop=r[22],dropRolls=0 if not r[21]&15 else 1+(r[21]&15)**2//2,
            address=f'{0x80000000+addr:08X}')
        entries.append(entry)
    if names[113]!='ピクシー' or skills[42]['jp']!='ディア' or names[111]!='ジャックフロスト':raise ValueError('Glyph check')
    return entries,skills,COLUMNS,list(enumerate(names[294:],294))

def export(db):
    entries,skills,cols,extra=db
    def save(name,headers,rows):
        with (b.OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(headers);w.writerows(rows)
    save('demons.csv',['ID','English label','Japanese','Race ID','Race label','Race JP','Level','HP','MP',
         'Strength','Intelligence','Magic','Vitality','Agility','Luck','Attack','Accuracy','Defense','Evasion','Magic attack','Magic effect',
         'Alignment band','Alignment byte','AI pattern','Skills by ID','Skill labels','Encounter rows','Affinity row',*cols,'Address'],
         ([r['id'],r['name'],r['jp'],r['raceId'],r['race'],r['raceJP'],r['level'],r['hp'],r['mp'],*r['stats'],*r['derived'],
          r['alignment'] if r['id']!=255 else '',r['alignmentByte'],r['pattern'],
          ' / '.join(str(i) if i!=255 else '-' for i in r['skills']),
          ' / '.join(skills[i]['name'] if i!=255 else '-' for i in r['skills']),
          ' '.join(str(a) for a,_ in r['areas']),r['row'],*r['aff'],r['address']] for r in entries))
    save('skills.csv',['ID','English label','Japanese','Column','Cost field','Power field','Target byte','Effect mask'],
         ([x['id'],x['name'],x['jp'],cols[x['aff']],x['cost'],x['power'],x['target'],x['effect']] for x in skills))
    save('extra-labels.csv',['Pointer index','Label only'],extra)

def build(exe,data):
    db=extract(exe)
    original=b.ADDITIONAL[:]
    try:
        b.ADDITIONAL.extend((a,a,n.replace('_',' ').capitalize(),t+' Paired C tests passed on English v1.1.') for a,_,n,t in INDEX)
        decisions.build(exe,data)
    finally:b.ADDITIONAL[:]=original
    export(db)
    lab=(b.ROOT/'tools/panels/compendium_panel.html').read_text(encoding='utf-8-sig')
    lab=lab.replace('/*COMPENDIUM*/null',json.dumps(db,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    html=(b.OUT/'SMT1-Enemy-AI-and-Talk.html').read_text(encoding='utf-8')
    for old,new in [
        ("(s<64?'Spell ':'Skill ')+s,why+", "(s<64?'Spell ':'Skill ')+s+' / '+"
         +json.dumps([k['name'] for k in db[1]])+"[s],why+"),
        ('PSX enemy AI and Talk','PSX demon compendium'),
        ('<button id="aiBtn" aria-pressed="true">','<button id="bookBtn" aria-pressed="true">Compendium</button><button id="aiBtn" aria-pressed="false">'),
        ('<div id="ai">',lab+'\n<div id="ai" hidden>'),
        ('function view(show){',"""function view(show){
  by('book').hidden=true;by('bookBtn').setAttribute('aria-pressed',false);"""),
        ("by('aiBtn').onclick", """by('bookBtn').onclick=()=>{
  view(false);by('lab').hidden=true;by('homeBtn').setAttribute('aria-pressed',false);
  by('book').hidden=false;by('bookBtn').setAttribute('aria-pressed',true);
 };
 by('aiBtn').onclick"""),
        ("querySelectorAll(':is(#lab,#combat,#ai) .jump')","querySelectorAll(':is(#lab,#combat,#ai,#book) .jump')"),
        ('connectBattle();','connectBattle();\nconnectBook();'),
        ('Names and specific dialogue lines remain unverified.','English labels are editorial. Dialogue lines remain unverified.')]:
        if old not in html:
            if old.startswith('Names and'):continue
            raise ValueError('Template changed '+old)
        html=html.replace(old,new)
    functions=json.JSONDecoder().raw_decode(html.split('const [all,modules,refs,total]=')[1])[0][0]
    links=set(re.findall('data-pc="([A-F0-9]{8})"',html))|{'801230B0'}
    if links-{r[1] for r in functions if r[3]=='Battle'}:raise ValueError('Unresolved address')
    output=b.OUT/'SMT1-Demon-Compendium.html'
    output.write_text(html,encoding='utf-8')
    print('PASS ',len(links),'map links. 294 slots, 118 skills, 16 extra labels.',output.name)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    cli.add_argument('--compare',action='store_true')
    opts=cli.parse_args()
    en=load(opts.root,'en-v1.1')
    if opts.compare:compare(en,load(opts.root,'jp'))
    build(*en)
