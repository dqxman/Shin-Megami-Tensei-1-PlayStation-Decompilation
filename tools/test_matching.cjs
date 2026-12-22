'use strict';
const api = require('./matching_report.cjs');
function ok(v, label) { if (!v) throw new Error(label); }
function mustFail(input,label) {
  let rejected=false;
  try { api.run(input); } catch { rejected=true; }
  ok(rejected,label);
}
const a={function:'example',unit:'first',region:'Main',address:'80010100',original_bytes:8,built_bytes:8,
         opt:2,assembler:'2.81',layout:'common',G:8,result:'exact',target:'0102030405060708',base:'0102030405060708'};
const b={...a,address:'80010108',function:'other',base:'0102030405060709',result:'different'};
const c={...a,region:'OV2',address:'80100000',layout:'extern',G:0,base:'01020304',built_bytes:4,result:'different'};
const d={...c,region:'OV1'};
const result=api.run([b,d,c,a]);
const m=result.report.measures;
ok(m.total_functions===4 && m.matched_functions===1 && m.matched_code==="8" && m.total_code==="32" &&
   m.matched_code_percent===25 && m.total_units===3 && m.complete_units===0, 'Bad totals');
ok(result.report.units[0].functions[1].address==="8", "Wrong section offset");
ok(result.manifest.versions[result.manifest.default].report==="report.json", "Manifest");
ok(!JSON.stringify(result.report).includes(a.target), "Unexpected binary in report");
ok(result.html.includes('Same size, different bytes'),"Dashboard");
mustFail([{...b,result:'exact'}],"One byte change counted as exact");
mustFail([a,{...a,function:'alsoHere'}],"Overlap");
mustFail([a,{...b,function:a.function}],"Duplicate symbol");
mustFail([{...c,result:'unresolved missing'}],"Unlinked");
mustFail([{...a,base:""}],"Missing bytes");
mustFail([{...a,unit:"../bad"}],"Invalid path");
mustFail([{...a,G:0}],"Wrong profile");
mustFail([{...a,original_bytes:4}],"Wrong size");
mustFail([],"Empty build");

function inspect(bundle,rows) {
  const expected=new Map();
  for (const row of rows) {
    const key='sample/'+row.region+'/'+row.unit;
    if(!expected.has(key)) expected.set(key,[]);
    expected.get(key).push(row);
  }
  ok(bundle.config.units.length===expected.size,'Unit count');
  for (const u of bundle.config.units) {
    const list=expected.get(u.name).sort((a,b)=>parseInt(a.address,16)-parseInt(b.address,16));
    expected.delete(u.name);
    for (const key of ['target','base']) {
      const hex=bundle.objects[u[key+'_path']];
      const bytes=Uint8Array.from(hex.match(/../g),x=>parseInt(x,16));
      const view=new DataView(bytes.buffer);
      const i32=i=>view.getUint32(i,true), i16=i=>view.getUint16(i,true);
      const s=i32(32);
      ok(hex.startsWith("7f454c46010101") && i16(16)===1 && i16(18)===8 &&
         i16(46)===40 && i16(48)===5 && i16(50)===4 && s+200===bytes.length, 'ELF header');
      const text=i32(s+56),symbols=i32(s+96),strings=i32(s+136);
      ok(i32(s+100)===(list.length+1)*16 && i32(s+104)===3 && i32(s+108)===1, "symtab");
      let cursor=0;
      list.forEach((r,i)=>{
        const sym=symbols+16*(i+1),start=strings+i32(sym);
        const name=String.fromCharCode(...bytes.slice(start,bytes.indexOf(0,start)));
        const n=i32(sym+8);
        ok(name===r.function && i32(sym+4)===cursor && i16(sym+14)===1 &&
           bytes[sym+12]===18 && n*2===r[key].length, 'Function symbol');
        ok(hex.slice(2*(text+cursor),2*(text+cursor+n))===r[key], 'Text round trip');
        cursor+=n;
      });
      ok(cursor===i32(s+60),'Text size');
    }
  }
  ok(expected.size===0,'Missing groups');
}
inspect(result,[a,b,c,d]);
// Execute the dashboard's own filter code on a minimal local table.
const preview=api.run([{...a,previous:'different'},{...b,previous:'different'},
                       {...c,previous:'added'},{...d,previous:'different'}]);
ok(preview.html.includes('from 0 to 1') && preview.html.includes('1 newly mapped'),'History');
const controls=Object.fromEntries(['q','u','r','s','change','count','reset'].map(id=>[id,{value:''}]));
const table=[...preview.html.matchAll(/<tr data-change="(\w+)" data-status="(\w+)">(.*?)<\/tr>/g)]
  .map(([,change,status,html])=>({dataset:{change,status},
       cells:[...html.matchAll(/<td>(.*?)<\/td>/g)].map(([,textContent])=>({textContent}))}));
require('node:vm').runInNewContext(preview.html.split('<script>')[1].split('</script>')[0],{
  document:{getElementById:id=>controls[id],querySelectorAll:()=>table}
});
function shown(value,expected) {
  controls.change.value=value;
  controls.change.oninput();
  ok(table.filter(row=>!row.hidden).length===expected,'Filter '+value);
}
shown('original',3);
shown('gain',1);
ok(controls.count.textContent.includes('8 / 8 bytes matched'),'Filtered byte count');
shown('added',1);
controls.s.value='exact';
shown('added',0);
controls.reset.onclick();
ok(table.length===4 && table.every(row=>!row.hidden),'Reset filters');
console.log("PASS - exact matches, overlays, input rejection, ELF symbols and text");
