"""Identify PS1 library tags and compare independent, fully relocated builds."""
import argparse, csv, json, re, struct, subprocess
import os
import shutil
from collections import Counter
from pathlib import Path
from compiler_probes import ROOT, probes, local_pointers, typed_source
from compiler_tools import prepare
from function_map import MAIN, SLOT, WINDOWS, TABLE
from verify import load, DEFAULT, BLOCK
from leaf_test import test as leaf_check

OUT=ROOT/'build'
GP=0x800b6c5c

def analyze(exe,data):
    base=struct.unpack_from('<I',exe,24)[0]
    entry=struct.unpack_from('<I',exe,16)[0]
    if base!=MAIN: raise ValueError('Unexpected base')
    resident=exe[BLOCK:]
    tags=[(f'{MAIN+m.start():08X}',m[1][0],f'{m[2][0]:02X}') for m in
          re.finditer(rb'Ps([\x00-\x1f])\0\0\0(.)\0',resident,re.S) if m.start()%4==0]
    boot=struct.unpack_from('<48I',resident,entry-base)
    gps=[((a&65535)<<16)+signed(b) for a,b in zip(boot,boot[1:])
         if a>>16==0x3c1c and b>>16==0x279c]
    if gps!=[GP]: raise ValueError(f'Unexpected startup GP {gps}')
    offsets=struct.unpack_from('<9I',resident,TABLE-base)
    blocks={None:resident,**{i:data[a:b] for i,(a,b) in enumerate(zip(offsets,offsets[1:]))}}
    scan={}
    for i,(name,l,h,_) in enumerate(WINDOWS):
        if not i: l,h=0x4098,0x60000  # Resident sample, exclude startup and late libraries.
        buf=blocks[i-1 if i else None][l:h]
        w=struct.unpack(f'<{(h-l)//4}I',buf)
        gp=[signed(t) for t in w if t>>21&31==28 and t>>26 in (9,32,33,35,36,37,40,41,43)]
        scan[name]=dict(words=len(w),gp=len(gp),offsets=len(set(gp)),
            addiu1=sum(t>>21==9<<5 and t&65535==1 for t in w),
            ori1=sum(t>>21==13<<5 and t&65535==1 for t in w),
            div=sum(t&0xfc00003f in (26,27) for t in w),
            brk=sum(t&0xfc00003f==13 for t in w))
    return blocks,dict(tags=tags,gp=f'{GP:08X}',windows=scan)

def signed(v):
    return ((v&65535)^32768)-32768

def original(blocks,spec):
    a,b,ov=spec
    addr=a-(MAIN if ov is None else SLOT)
    buf=blocks[ov][addr:addr+b-a]
    if addr<0 or b<=a or len(buf)!=b-a or len(buf)%4: raise ValueError(spec)
    return buf

def link(obj,fn,addr,symbols):
    start,end=fn['start'],fn['end']
    w=obj['words'][start:end]
    seen=set()
    for r in obj['relocations']:
        pos=r['offset']
        if not start*4<=pos<end*4: continue
        if pos%4 or pos in seen: raise ValueError('Overlapping or unaligned relocation')
        seen.add(pos)
        t=r['target']
        if t['kind']=='symbol':
            v=symbols[t['name']]+t['addend']
        elif t['kind']=='section' and t['section'] in ('.rdata', '.sdata'):
            v = obj.get('placements', {})[fn['name'], t['section'], t['offset']]
        elif t['kind']=='section' and t['section']=='.text':
            label=t.get('label','')
            if label in symbols:
                target=next(f for f in obj['functions'] if f['name']==label)
                if t['offset']!=target['start']*4: raise ValueError(label)
                v=symbols[label]
            elif start*4<=t['offset']<end*4:
                v=addr+t['offset']-start*4
            else:
                raise KeyError(label)
        else:
            raise KeyError(str(t))
        kind=r['kind']
        if kind=='GPREL16':
            v-=GP
            if not -32768<=v<=32767: raise ValueError('GP out of range')
        elif kind=='HI16': v=(v+0x8000)>>16
        elif kind=='MIPS26':
            if v%4 or v>>28!=addr>>28: raise ValueError('Bad jump')
            v>>=2
        elif kind!='LO16': raise ValueError(kind)
        mask=0x3ffffff if kind=='MIPS26' else 0xffff
        if r['fieldMask']!=mask: raise ValueError(kind)
        j=pos//4-start
        w[j]=(w[j]&~mask)|(v&mask)
    return struct.pack(f'<{len(w)}I',*w)

def node_runtime():
    """Find Node for both the desktop launcher and the isolated ZIP check."""
    override = os.environ.get('SMT_NODE')
    candidates = []
    if override:
        candidates.append(Path(override.strip('"')).expanduser())
    else:
        system_node = shutil.which('node.exe' if os.name == 'nt' else 'node')
        if system_node:
            candidates.append(Path(system_node))
        if os.name == 'nt':
            for env, suffix in [('ProgramFiles', 'nodejs/node.exe'),
                                ('ProgramFiles(x86)', 'nodejs/node.exe'),
                                ('LOCALAPPDATA', 'Programs/nodejs/node.exe')]:
                if os.environ.get(env):
                    candidates.append(Path(os.environ[env]) / suffix)
            cache = Path.home() / '.cache' / 'codex-runtimes'
            for pattern in ('codex-*/dependencies/node/bin/node.exe',
                            'codex-*/dependencies/node/node.exe',
                            'codex-*/node/bin/node.exe',
                            'codex-*/node/node.exe'):
                candidates.extend(sorted(cache.glob(pattern)))
    checked = set()
    for candidate in candidates:
        if not candidate.is_absolute() or candidate in checked or not candidate.is_file():
            continue
        checked.add(candidate)
        try:
            result = subprocess.run([str(candidate), '--version'], capture_output=True,
                                    text=True, timeout=10, check=True)
        except (OSError, subprocess.SubprocessError) as error:
            print(f'Cannot start {candidate} ({error})')
            continue
        version = result.stdout.strip()
        match = re.match(r'^v(\d+)\.', version)
        if match and int(match[1]) >= 22:
            print(f'Using Node.js {version} from {candidate}', flush=True)
            return str(candidate)
        print(f'Skipping {candidate} ({version}). Node.js 22 or newer is required.')
    raise SystemExit('Cannot find Node.js 22 or newer. Install Node.js LTS from '
                     'https://nodejs.org/ or set SMT_NODE to the full path of node.exe, '
                     'then run the build again.')

def compile_candidates(units, layout_source=local_pointers):
    src={u:dict(extern=s,common=layout_source(u,s)) for u,(s,_,_) in units.items()}
    for unit,sources in src.items():
        for mode,body in sources.items():
            dest=OUT/'compiler-src'/mode
            dest.mkdir(parents=True,exist_ok=True)
            (dest/(unit+'.c')).write_text(body,encoding='utf8',newline='\n')
    run=subprocess.run([node_runtime(),ROOT/'tools/compile_probes.mjs'],input=json.dumps(src).encode(),
                       stdout=subprocess.PIPE,check=True,cwd=ROOT)
    return json.loads(run.stdout)

def compare(objects,units,targets,ref=None):
    rows=[]
    for obj in objects:
        u=obj['unit']
        _,symbols,specs=units[u]
        funcs={f['name']:f for f in obj['functions']}
        for name,spec in specs.items():
            a,b,ov=spec
            want=original(targets,spec)
            other=original(ref,spec) if ref else None
            f=funcs[name]
            try:
                code=link(obj,f,a,symbols)
                status='exact' if code==want else 'different'
            except KeyError as err:
                code=None
                status=f'unresolved {err}'
            rows.append(dict(unit=u,function=name,region='Main' if ov is None else f'OV{ov}',
                address=f'{a:08X}',original_bytes=b-a,built_bytes=4*(f['end']-f['start']),
                opt=obj['opt'],G=obj['gpSize'],layout=obj['layout'],assembler=obj['aspsxVersion'],
                result=status,jp_identical=want==other if ref else '',
                jp_exact=code==other if ref else ''))
    return rows

def validate(rows,units):
    expected={(u,n) for u,(_,_,spec) in units.items() for n in spec}
    if len(rows)!=len(expected) or {(r['unit'],r['function']) for r in rows}!=expected:
        raise ValueError('Missing or repeated probe')
    last={}
    for r in sorted(rows,key=lambda r:r['address']):
        start=int(r['address'],16)
        if start<last.get(r['region'],0): raise ValueError('Overlapping ranges')
        last[r['region']]=start+r['original_bytes']

def verify_leaf(objects,units,blocks):
    obj,=[o for o in objects if (o['unit'],o['opt'],o['layout'],o['aspsxVersion'])==
          ('leaf',2,'common','2.81')]
    _,syms,specs=units['leaf']
    functions={f['name']:f for f in obj['functions']}
    return sum(leaf_check(n,original(blocks,spec),link(obj,functions[n],spec[0],syms))
               for n,spec in specs.items())

def select(rows,opt=2,asm='2.81'):
    return [r for r in rows if r['opt']==opt and r['assembler']==asm and
        (r['G'],r['layout'])==((8,'common') if r['region']=='Main' else (0,'extern'))]

def summary(rows):
    matched=[r for r in rows if r['result']=='exact']
    return dict(probes=len(rows),exact=len(matched),bytes=sum(r['original_bytes'] for r in matched),
                unlinked=sum(r['result'].startswith('unresolved') for r in rows))

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT,help='Disc folder or verified English BIN')
    cli.add_argument('--compare',action='store_true',help='Check Japanese reference too')
    cli.add_argument('--scan-only',action='store_true')
    cli.add_argument('--baseline',action='store_true',help='Omit the C layout refinements')
    args=cli.parse_args()
    OUT.mkdir(exist_ok=True)
    blocks,en=analyze(*load(args.root,'en-v1.1'))
    meta={'en':en}
    jp=None
    if args.compare:
        jp,meta['jp']=analyze(*load(args.root,'jp'))
    for key,m in meta.items():
        print(key,'library version bytes',dict(Counter(t[2] for t in m['tags'])),'GP',m['gp'])
        for k,v in m['windows'].items(): print(k,v['words'],'words,',v['gp'],'GP references')
    if not args.scan_only:
        prepare()
        units={u:(s if args.baseline else typed_source(u,s),y,f) for u,s,y,f in probes()}
        objects=compile_candidates(units)
        rows=compare(objects,units,blocks,jp)
        chosen=select(rows)
        validate(chosen,units)
        meta['baseline']=args.baseline
        if not args.baseline:
            meta['leaf_cases']=verify_leaf(objects,units,blocks)
            print('Leaf test cases',meta['leaf_cases'])
        meta['tools']={'compiler':'psyq-wasm 1.0.0 / GCC 2.8.1','assembler':'psyq-asm 0.2.0'}
        meta['reference']={k:summary([r for r in chosen if r['region']==k])
                           for k in sorted(set(r['region'] for r in chosen))}
        meta['profiles']={}
        for a in ['2.77','2.81']:
            for o in [1,2,3]:
                for layout,g in [('extern',0),('extern',8),('common',8),('split',None)]:
                    part=select(rows,o,a) if g is None else [r for r in rows if
                        (r['opt'],r['assembler'],r['layout'],r['G'])==(o,a,layout,g)]
                    k=f'{a} O{o} {layout} G{g}' if g is not None else f'{a} O{o} split'
                    validate(part,units)
                    meta['profiles'][k]=summary(part)
                    print(k,meta['profiles'][k])
        for name,subset in [('compiler-matrix',rows),('compiler-results',chosen)]:
            if args.baseline: name+='-baseline'
            with (OUT/(name+'.csv')).open('w',encoding='utf8',newline='') as file:
                writer=csv.DictWriter(file,fieldnames=list(subset[0]))
                writer.writeheader()
                writer.writerows(subset)
        print('Reference configuration (O2 split, ASPSX 2.81)',summary(chosen))
    suffix='-scan' if args.scan_only else '-baseline' if args.baseline else ''
    (OUT/f'compiler-id{suffix}.json').write_text(json.dumps(meta,indent=2)+'\n')

if __name__=='__main__':
    main()
