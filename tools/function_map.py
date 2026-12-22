"""Build read-only function and call-site maps from the verified English v1.1 image."""
import argparse
import csv
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path
from archive import TABLE, COUNT
from check import ROUTINES
from verify import load, DEFAULT

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build'
MAIN = 0x80010000
SLOT = 0x80117790
JRA = 0x03e00008
# Conservative scan windows, as offsets from the start of each loaded segment.
WINDOWS = [
    ('Main',0x3fd4,0x8e804,'Resident game and library code'),
    ('OV0',0x614,0xd754,'Status and settings'),
    ('OV1',0x514,0x8f7c,'Party commands and lists'),
    ('OV2',0x480,0x78ac,'Level and result labels, role uncertain'),
    ('OV3',0x44,0x1320,'Terminal movie caller'),
    ('OV4',0x374,0xc890,'Cost and condition labels'),
    ('OV5',0x104,0x3c44,'Role unknown'),
    ('OV6',0x80,0x2490,'Text input controls'),
    ('OV7',0x6e0,0x52a0,'Opening and ending sequences')
]

# Only curated anchors get semantic labels. Values after the entry are
# a reference site and a human-readable explanation of the observed evidence.
ANCHORS = {
 'Main': {
  0x80013fdc: ('Startup','Boot entry',0x8001407c,'Header entry. Clears memory and calls the main wrapper.'),
  0x80014098: ('Startup','Main wrapper',0x800140a8,'Calls initialization and then the repeating update loop.'),
  0x800141b4: ('Startup','Update loop',0x8001420c,'Jumps back to 800141BC after a sequence of calls.'),
  0x8001421c: ('Startup','Initialize subsystems',0x8001423c,'Calls archive setup during startup.'),
  0x80015714: ('Field map','Field map update',0x80015810,'References FieldMapProc and three pairs of coordinate readouts.'),
  0x80015824: ('Field map','Field map cleanup',0x8001582c,'References FieldMapKill.'),
  0x800158ec: ('Field map','Field map close',0x800158fc,'References FieldMapClose1.'),
  0x800198bc: ('Loading','Locate DATA.BIN',0x800198d8,'Looks up the disc path and converts the CD position into a sector.'),
  0x80019958: ('Loading','Process archive requests',0x800199e4,'Combines the archive base sector with an offset from 8009E940.'),
  0x80019c58: ('Loading','Queue archive request',0x80019ca8,'Compares the index with eight. Slots below eight have a separate path.'),
  0x8001a2c0: ('Loading','Block 10 handler',0x8001a3b0,'English-specific loader calls an entry at 801281B8. Destination excluded from the map.'),
  0x8003022c: ('Battle','Battle start callback',0x80030288,'Battle_Start marker. Calls 8003102C and 80029398, then conditionally sets flag 0x20.'),
  0x8003102c: ('Battle','Encounter update',0x800311e8,'EncCan counter marker. Called by the battle start and escape callbacks.'),
  0x80032d08: ('Battle','Escape callback',0x80033014,'Escape_From_Battle marker. Callback address referenced at 8002F888.'),
  0x80037a50: ('Events','Dream sequence update',0x80037b6c,'Dream_Proc marker followed by coordinate logging.'),
  0x80044960: ('Loading','Scene dispatch table',0x8004497c,'Reads the table at 80011000. Two rows pair block indices 0 and 1 with overlay addresses.'),
  0x80044ea4: ('Field map','Map change handler',0x80044f68,'References the map-change diagnostic with position and direction.'),
  0x800461a0: ('Movies','Stream playback entry',0x800461a0,'Called at 800470C0 with a path and six other arguments. Decoder not tested.'),
  0x80046ff0: ('Movies','Movie selector',0x80047008,'Seven-way table at 800111D4. Invalid IDs return -1.'),
  0x80049bf4: ('Settings','Options text',0x80049c08,'References the options label table beginning with message speed.'),
  0x800610ac: ('Save data','Save identifier setup',0x80061328,'Copies bytes from the game-specific save identifier. Read/write direction unverified.'),
  0x80061a0c: ('Save data','Save identifier helper',0x80061a2c,'Another reference to the same identifier. Called repeatedly by the save code.'),
  0x8007306c: ('Loading','Disc path lookup',0x8007306c,'Receives the archive filename from 800198D8.'),
  0x800743bc: ('Loading','CD position to sector',0x80074438,'Converts packed-decimal minutes, seconds and frames to LBA.'),
  0x800923b4: ('Diagnostics','Formatted output helper',0x800923b4,'Shared call target for field map, battle and event diagnostic text.'),
 },
 'OV0': {
  0x8011fbe0: ('Status','Alignment and stats',0x8011fe90,'References alignment, level, max HP and max MP labels.'),
  0x80120794: ('Settings','Battle options text',0x801208c0,'References battle effects, message speed and auto-battle options.'),
 },
 'OV1': {
  0x80117d40: ('Party','Command list',0x80117ee0,'References the command table at block offset 0x8F7C, including magic, item and equipment.'),
  0x80119c40: ('Party','Roster labels',0x8011a010,'References name, race and level column headings.'),
 },
 'OV3': {0x80118704: ('Movies','Terminal sequence',0x801187a8,'Calls the selector with movie ID 4.')},
 'OV4': {0x8011d944: ('Status','Condition labels',0x8011d95c,'References the table of status conditions, including poison, sleep and shock.')},
 'OV6': {0x80118aa0: ('Text input','Input controls',0x80118c84,'References symbol selection, cursor controls and finish. The exact prompt is unknown.')},
 'OV7': {
  0x80117f78: ('Movies','Opening sequences',0x8011800c,'Calls the selector for the publisher logo and both openings.'),
  0x8011b3fc: ('Movies','Ending sequence',0x8011b420,'Calls the selector with movie ID 6.'),
  0x8011bb5c: ('Credits','Credit list reference',0x8011bc50,'References a pointer table at offset 0x52A0 pointing back into the credit text.')
 }
}

def hx(x):
    return f'{x:08X}'


def discover(exe,data):
    offsets = struct.unpack_from(f'<{COUNT}I',exe,TABLE-MAIN+2048)
    blocks = [exe[2048:]]+[data[a:b] for a,b in zip(offsets[:8],offsets[1:9])]
    targets,frames,callers = defaultdict(set),defaultdict(set),defaultdict(list)
    modules,edges = [],[]
    for ix,(mod,lo,hi,role) in enumerate(WINDOWS):
        block = blocks[ix]
        base = SLOT if ix else MAIN
        disk = offsets[ix-1] if ix else 2048
        w = struct.unpack(f'<{len(block)//4}I',block)
        if hi > len(block) or w[hi//4-2] != JRA:
            raise ValueError(f'Unexpected end in {mod}')
        for i in range(lo//4,hi//4):
            a = base+4*i
            if w[i]>>16 == 0x27bd and w[i]&0x8000:
                frames[mod].add(a)
            if w[i]>>26 != 3:
                continue
            t = ((a+4)&0xf0000000) | ((w[i]&0x3ffffff)<<2)
            if MAIN+WINDOWS[0][1] <= t < MAIN+WINDOWS[0][2]:
                dest = 'Main'
            elif ix and base+lo <= t < base+hi:
                dest = mod
            elif not ix and SLOT <= t < SLOT+0xe000:
                dest = 'Shared slot'
            else:
                dest = 'Unresolved'
            edges.append([mod,hx(a),dest,hx(t)])
            if dest in ('Shared slot','Unresolved'):
                continue
            targets[dest].add(t)
            callers[dest,t].append(mod+' '+hx(a))
        # Estimate the placement independently using call destinations minus
        # stack-frame offsets. Reject an overlay if another placement wins.
        support = 0
        if ix:
            observed = {int(t,16) for src,_,_,t in edges if src==mod and 0x80110000 <= int(t,16) < 0x80130000}
            votes = Counter(t-(f-base) for t in observed for f in frames[mod])
            support = votes[SLOT]
            if not support or max(votes.values()) != support:
                raise ValueError('Inconsistent slot for '+mod)
        modules.append(dict(id=mod,role=role,room=hx(base),lo=hx(base+lo),end=hx(base+hi),
                            source=hx(disk+lo),support=support))
    rows = []
    for ix,(mod,lo,hi,_) in enumerate(WINDOWS):
        base = SLOT if ix else MAIN
        disk = offsets[ix-1] if ix else 2048
        w = struct.unpack(f'<{len(blocks[ix])//4}I',blocks[ix])
        named = ANCHORS.get(mod,{}).copy()
        if ix == 0:
            for key,(a,size) in ROUTINES.items():
                named.setdefault(a,('Helpers',key,a,f'Local C test covers a {size}-byte original routine.'))
        direct = targets[mod]
        # A frame setup can come several instructions after the true entry.
        # Only add stand-alone frame guesses immediately following a return
        # and its delay slot, or at the start of the reviewed code window.
        guesses = set()
        for f in frames[mod]:
            if f in direct or f in named: continue
            if f == base+lo or w[(f-base)//4-2]==JRA:
                guesses.add(f)
        for a in sorted(direct | guesses | set(named)):
            if not base+lo<=a<base+hi: raise ValueError('Address outside scan window')
            group,name,site,why = named.get(a,('Unlabeled','',0,''))
            evidence = []
            if a in direct: evidence.append('direct call')
            if a in frames[mod]: evidence.append('stack frame')
            if name: evidence.append('reviewed')
            if not why: why = 'Candidate from a direct call.' if a in direct else 'Provisional frame at a boundary. No direct call observed.'
            rows.append([mod,hx(a),hx(disk+a-base),group,name,' + '.join(evidence),
                         len(callers[mod,a]),hx(site) if site else '',why])
    return modules,rows,edges


def publish(exe,data):
    modules,rows,edges = discover(exe,data)
    OUT.mkdir(exist_ok=True)
    for filename,head,contents in [
        ('functions.csv','module address file_offset system label evidence direct_calls reference_site notes',rows),
        ('calls.csv','module call_site target_module target_address',edges)]:
        with (OUT/filename).open('w',encoding='utf-8-sig',newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(head.split())
            writer.writerows(contents)
    direct = sum(row[6]>0 for row in rows)
    reviewed = sum(bool(row[4]) for row in rows)
    grouped = defaultdict(list)
    for src,site,dst,addr in edges:
        if dst not in ('Unresolved','Shared slot'):
            grouped[dst+addr].append(src+' / '+site)
    payload = json.dumps([rows,modules,grouped,len(edges)],separators=(',',':')).replace('<',r'\u003c')
    template = (ROOT/'tools/panels/map_template.html').read_text(encoding='utf-8')
    page = template.replace('/*DATA*/null',payload)
    (OUT/'SMT1-Function-Map.html').write_text(page,encoding='utf-8')
    print(f'{len(rows):,} candidate starts / {direct:,} direct targets / {reviewed} labeled')
    print(f'{len(edges):,} JAL sites. Output: {OUT}')
    return rows,edges


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    cli.add_argument('--test',action='store_true',help='Run the two dispatch tests after mapping')
    args = cli.parse_args()
    exe,data = load(args.root,'en-v1.1')
    publish(exe,data)
    if args.test:
        from dispatch_test import verify_dispatch
        verify_dispatch(exe)
