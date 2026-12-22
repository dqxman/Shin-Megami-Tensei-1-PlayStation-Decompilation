"""Generate one self-contained English battle explorer and a linked code index."""
from pathlib import Path
import argparse,csv,json,struct
import function_map as fm
from battle_index import INDEX
from verify import DEFAULT,load
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build'
ADDITIONAL=[
 (0x29398,0x29454,'Field object update','Iterates 220 entries, updating eligible objects and then a selected object.'),
 (0x2f440,0x2f460,'Current dungeon region','Uses field coordinates at 5B80 and 5B84 as input to the region lookup.'),
 (0x2f4a0,0x2f4ec,'Facing modifier','Tests a direction opposite to facing for result 2 or 3. Precise map semantics unverified.'),
 (0x2f7d4,0x2f888,'Select callback on battle exit','Input 1 selects the escape callback. Resets the meter at 8002F8AC.'),
 (0x303c0,0x3058c,'Dungeon step and battle setup','Two tile checks, encounter test, optional turn, then installation of 8003022C.'),
 (0x309a4,0x30b50,'Turn update','Copies the normalized angle to 5B86, clears pending 5BB2 when equal to one.'),
 (0x31370,0x31410,'Prepare turn','Turn codes 2, 3 and 4 set target angles with offsets +1024, +2048 and -1024.'),
 (0x4461c,0x446fc,'Check dungeon scene requests','A consumed battle request leads to the scene dispatcher with index 1.'),
 (0x4af48,0x4af54,'Secondary region roll','Calls the weighted selector with table family zero. Additional random draw.'),
 (0x4aadc,0x4ab2c,'Weighted threshold lookup','Scan threshold bytes using one random byte. Zero entries are skipped.'),
 (0x4b690,0x4b6a0,'Enemy text pointer','Indexes a pointer table by ID. Used by OV0 at 80119104. Display names unverified.'),
 (0x117da4,0x117dac,'Battle overlay entry','Scene 1 start pointer. Branches to 8011818C or 80117F98.'),
 (0x117de4,0x117e00,'Initialize overlay state','Clears six halfwords and stores the input at offset A.'),
 (0x117e0c,0x117e10,'Overlay completion status','Reads the halfword at 801252AA. Main polls it from 80044D1C.'),
 (0x118024,0x1180d4,'Dungeon battle setup','Reads the current encounter region. On exit calls 8002F7D4 at 80118134.'),
 (0x11818c,0x1181e4,'Create scene task','Registers callback 8011820C and initializes with mode 1.'),
 (0x118908,0x1189d0,'Initialize battle task','Initializes workspace and installs 801189EC as callback.'),
 (0x1189ec,0x118b3c,'Build enemy formation','Five states. Ordinary path chooses an ID and count. Slots start at 16 and optionally 20.'),
 (0x118f8c,0x118ff8,'Battle state dispatcher','17 table entries at 801177EC indexed by the halfword at task data +1000.'),
 (0x119568,0x1195e4,'Battle teardown','Releases workspace and resets the encounter meter.'),
 (0x122028,0x122034,'Allocate battle workspace','Allocates 288 bytes. Halfword at +6 comes from 8004EA90.'),
]
def enrich():
    fm.WINDOWS[1]=(*fm.WINDOWS[1][:3],'Battle, status and settings')
    for a,site,label,note in ADDITIONAL+[(a,a,n.replace('_',' ').capitalize(),text+' C reconstruction tested.') for a,_,n,text in INDEX]:
        mod='OV0' if a>=0x117790 else 'Main'
        fm.ANCHORS[mod][a+0x80000000]=('Battle',label,site+0x80000000,note)
    fm.ANCHORS['Main'][0x8003102c]=('Battle','Field movement update',0x8003116c,'Handles coordinates, turn updates and a countdown. Also logs EncCan. The meter check is at 8004F154.')
def region(exe,data,a,b):
    return data[a-0x117790:b-0x117790] if a>=0x117790 else exe[a-0xf800:b-0xf800]
def compare(en,jp):
    spans=[(a,b,n) for a,b,n,_ in INDEX]+[(0xa91d4,0xa9554,'encounter rows'),(0xa5edc,0xa7cb8,'record region'),(0xb72a4,0xb72ac,'count offsets')]
    for a,b,name in spans:
        chunk=region(*en,a,b)
        if len(chunk)!=b-a or chunk!=region(*jp,a,b):raise ValueError('Region difference: '+name)
    print('PASS  Original EN and JP code identical in all 30 reviewed ranges. Row, record and offset regions also identical.')
def build(exe,data):
    enrich()
    rows,_=fm.publish(exe,data)
    raw=region(exe,data,0xa91d4,0xa9554)
    records=region(exe,data,0xa5edc,0xa7cb8)
    delta=struct.unpack('8b',region(exe,data,0xb72a4,0xb72ac))
    codes={i:records[i*26+14]>>4 for i in sorted(set(raw))}
    if len(codes)!=182 or len(raw)!=896:raise ValueError('Table boundaries')
    tables=[list(raw[n:n+16]) for n in range(0,len(raw),16)]
    with (OUT/'encounters.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['row','enemy_id','slots_out_of_16','size_code','group_sizes_for_each_of_8_outcomes'])
        for row,t in enumerate(tables):
            for i in sorted(set(t)):
                k=codes[i]
                sizes=[k-7 if k>=8 else max(1,min(8,k+d)) for d in delta]
                writer.writerow([row,i,t.count(i),k,' '.join(map(str,sizes))])
    html=(OUT/'SMT1-Function-Map.html').read_text(encoding='utf-8')
    panel=(ROOT/'tools/panels/battle_panel.html').read_text(encoding='utf-8')
    panel=panel.replace('/*ENCOUNTERS*/null',json.dumps([tables,codes,delta],separators=(',',':')))
    html=html.replace('<h1>Function map</h1>',panel+'<div id="index" hidden><h1>Function map</h1>').replace('</main>','</div></main>')
    html=html.replace('draw()\n</script>','draw()\nconnectBattle();\n</script>').replace('PlayStation function map','PSX battle explorer')
    if 'connectBattle();' not in html:raise ValueError('Template changed')
    (OUT/'SMT1-Battle-Explorer.html').write_text(html,encoding='utf-8')
    print('Battle explorer ready. 56 rows / 182 unique IDs.')
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    cli.add_argument('--compare',action='store_true')
    opts=cli.parse_args()
    en=load(opts.root,'en-v1.1')
    if opts.compare:compare(en,load(opts.root,'jp'))
    build(*en)
