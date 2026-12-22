"""Combine the encounter browser, the combat lab and the evidence map."""
import argparse
import json
from pathlib import Path
import battle_map as b
from combat_index import INDEX
from verify import load, DEFAULT

TRACES = [
 (0x119378,0x11953c,'Main battle choices','Four menu routes lead to states 8, 10, 11 and 12.'),
 (0x11a040,0x11a324,'Fight / collect commands','State 8 reaches the command dispatcher and moves to state 9.'),
 (0x11d904,0x11d940,'Command dispatcher','Dispatches individual command handlers during selection.'),
 (0x11a52c,0x11a5a4,'Fight / resolve turns','State 9 constructs the queue and invokes the action handler.'),
 (0x119670,0x11980c,'Interaction state','State 10 calls into the main program before applying a result. Dialogue requirements are still unknown.'),
 (0x119a08,0x119aa4,'Escape state','State 11 can override a failed escape after repeated tries when flags permit.'),
 (0x119b64,0x119c9c,'Automatic commands','State 12 prepares actions on the automatic path.'),
 (0x11a7f8,0x11ada8,'Battle results','State 13 leads to reward handling.'),
 (0x11b180,0x11b4e0,'Act on a queue entry','Action state machine. One queued slot at a time.'),
 (0x11bf40,0x11c0e8,'Action cost and accuracy','Checks MP and the accuracy helper during action processing.'),
 (0x11c1dc,0x11c598,'Action power and affinity','Physical and skill calculations precede protection and affinity handling.'),
 (0x1234c0,0x123654,'Protection checks','Tests command and protection flags before ordinary affinity. Can clear the amount or write a result code.'),
 (0x11c85c,0x11c8d0,'Redirect a hit','Follows a redirected attack through action processing.'),
 (0x11c94c,0x11caac,'Guard and apply damage','Command 9 can reduce ordinary damage to a quarter, with a minimum of one. Exceptions apply.'),
 (0x123984,0x123a2c,'Defeat rewards','Per-enemy calculations feed reward totals before end-of-battle handling.'),
]

def compare(en,jp):
    b.compare(en,jp)
    for a,end,name,_ in INDEX:
        code=b.region(*en,a,end)
        if len(code)!=end-a or code!=b.region(*jp,a,end):
            raise ValueError('Different or missing combat code '+name)
    print('PASS  All',len(INDEX),'original combat spans identical across EN and JP.')

def build(exe,data):
    additions=TRACES+[(a,a,n.replace('_',' ').capitalize(),note+' Paired C tests passed on English v1.1.') for a,_,n,note in INDEX]
    original=b.ADDITIONAL[:]
    try:
        b.ADDITIONAL.extend(additions)
        b.build(exe,data)
    finally:
        b.ADDITIONAL[:]=original
    html=(b.OUT/'SMT1-Battle-Explorer.html').read_text(encoding='utf-8')
    records=b.region(exe,data,0xa5edc,0xa7cb8)
    fields=[]
    for i in range(0,len(records),26):
        r=records[i:i+26]
        fields.append([r[6],r[21]>>4,r[21]&15,r[22],r[23]>>4,r[23]&15])
    if len(fields)!=294:raise ValueError('Unexpected record count')
    panel=(b.ROOT/'tools/panels/combat_panel.html').read_text(encoding='utf-8-sig')
    panel=panel.replace('/*REWARDS*/null',json.dumps(fields,separators=(',',':')))
    replacements=[
        ('PSX battle explorer','PSX combat lab'),
        ('#lab',':is(#lab,#combat)'),
        ('<button id="homeBtn" aria-pressed="true">','<button id="combatBtn" aria-pressed="true">Combat lab</button><button id="homeBtn" aria-pressed="false">'),
        ('<div id="lab">',panel+'\n<div id="lab" hidden>'),
        ('function view(show){',"""function view(show){
  by('combat').hidden=true;by('combatBtn').setAttribute('aria-pressed',false);"""),
        ("by('homeBtn').onclick", """by('combatBtn').onclick=()=>{
  view(false);by('lab').hidden=true;by('homeBtn').setAttribute('aria-pressed',false);
  by('combat').hidden=false;by('combatBtn').setAttribute('aria-pressed',true);
 };
 by('homeBtn').onclick"""),
        ('Its individual combat commands still need tracing.','The Combat lab follows the next steps through command selection and turn resolution.'),
    ]
    for old,new in replacements:
        if old not in html:raise ValueError('Template changed '+old)
        html=html.replace(old,new)
    (b.OUT/'SMT1-Combat-Lab.html').write_text(html,encoding='utf-8')
    print('Combat lab ready. 294 record slots and',len(INDEX),'tested combat routines.')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path,nargs='?',default=DEFAULT)
    cli.add_argument('--compare',action='store_true')
    opts=cli.parse_args()
    en=load(opts.root,'en-v1.1')
    if opts.compare:compare(en,load(opts.root,'jp'))
    build(*en)
