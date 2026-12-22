'use strict';
// Portable core. The project calls this through Node on fresh, relocated bytes.
// A saved CSV can also supply the row metadata for a report-only snapshot.
const version = "SLPS_031.70-en-v1.1-sample";
function check(ok, msg) { if (!ok) throw new Error(msg); }
function groups(rows, key) {
  const map = new Map();
  for (const row of rows) {
    const k = key(row);
    if (!map.has(k)) map.set(k, []);
    map.get(k).push(row);
  }
  return [...map.entries()];
}
function unitName(r) { return "sample/" + r.region + "/" + r.unit; }
function validate(input, bytes) {
  check(Array.isArray(input) && input.length, "No functions");
  const rows = input.map(r => ({...r, size:Number(r.original_bytes), built:Number(r.built_bytes)}));
  const keys = new Set(), end = new Map();
  for (const r of rows) {
    for (const field of [r.function,r.unit]) check(typeof field==="string" && /^[A-Za-z_][A-Za-z0-9_]*$/.test(field), "Bad name");
    check(/^(Main|OV[0-7])$/.test(r.region) && /^80[01][0-9A-F]{5}$/.test(r.address), "Bad address or region");
    const main = r.region==="Main";
    check(Number(r.opt)===2 && String(r.assembler)==="2.81" &&
          Number(r.G)===(main?8:0) && r.layout===(main?"common":"extern"), "Wrong compiler profile");
    const id=unitName(r)+"/"+r.function;
    check(!keys.has(id), "Duplicate "+id);
    keys.add(id);
    for (const n of [r.size,r.built]) check(Number.isSafeInteger(n)&&n>0&&n<=0x200000&&n%4===0,"Bad size "+id);
    check(["exact","different"].includes(r.result),"Unresolved function "+id);
    check(r.result!=="exact" || r.size===r.built, "False size match "+id);
    if (bytes) {
      for (const [k,n] of [["target",r.size],["base",r.built]]) {
        check(typeof r[k]==="string" && r[k].length===2*n && /^[0-9a-f]+$/.test(r[k]),"Invalid object "+id);
      }
      check((r.target===r.base)===(r.result==="exact"),"Byte comparison disagrees for "+id);
    }
  }
  rows.sort((a,b)=>a.region===b.region ? parseInt(a.address,16)-parseInt(b.address,16) : a.region<b.region?-1:1);
  for (const r of rows) {
    const a=parseInt(r.address,16);
    check(a%4===0 && a>=(end.get(r.region)||0) && a+r.size<=0x80200000, "Overlapping or invalid range "+r.address);
    end.set(r.region,a+r.size);
  }
  return rows;
}
function measures(rows) {
  const exact = rows.filter(r=>r.result==="exact");
  const sum = list=>list.reduce((v,r)=>v+r.size,0);
  const total=sum(rows), matched=sum(exact), pct=100*matched/total;
  return {
    total_code:String(total), matched_code:String(matched), matched_code_percent:pct,
    total_functions:rows.length, matched_functions:exact.length,
    matched_functions_percent:100*exact.length/rows.length,
    total_units:new Set(rows.map(unitName)).size, complete_units:0,
    complete_code:"0", complete_code_percent:0, fuzzy_match_percent:pct
  };
}
function metadata(r) {
  return {complete:false,source_path:"src/"+r.layout+"/"+r.unit+".c",progress_categories:[r.region]};
}
function makeReport(rows) {
  const units=groups(rows,unitName).map(([name,list])=>{
    const m=measures(list);
    let offset=0;
    const functions=list.map(r=>{
      const f={name:r.function,size:String(r.size),address:String(offset),
               metadata:{virtual_address:String(parseInt(r.address,16))},
               fuzzy_match_percent:r.result==="exact"?100:0};
      offset+=r.size;
      return f;
    });
    return {name, measures:m, metadata:metadata(list[0]), functions,
      sections:[{name:".text",size:m.total_code,address:"0",fuzzy_match_percent:m.fuzzy_match_percent}]};
  });
  const categories=groups(rows,r=>r.region).map(([id,list])=>({
    id,name:(id==="Main"?"Resident program":"Overlay "+id.slice(2))+" (sample)",measures:measures(list)
  }));
  return {version:2,measures:measures(rows),units,categories};
}
function manifest() {
  return {default:version,versions:{[version]:{report:"report.json"}}};
}
// ELF32 MIPS-I little endian, ET_REL. These are comparison objects. The
// original addresses have already been resolved, so no fake relocations.
function elf(rows,field) {
  const data=new Array(52).fill(0);
  function put(where,value,n) {
    for (let i=0;i<n;i++) data[where+i]=(value>>>(8*i))&255;
  }
  function word(v) { put(data.length,v,4); }
  function chars(s) { for(const c of s) data.push(c.charCodeAt(0)); }
  function align() { while(data.length%4) data.push(0); }
  const text=data.length, symbols=[];
  let strings="\0";
  for (const row of rows) {
    const h=row[field];
    symbols.push([strings.length,data.length-text,h.length/2]);
    strings+=row.function+"\0";
    for (let i=0;i<h.length;i+=2) data.push(parseInt(h.slice(i,i+2),16));
  }
  const strtab=data.length;
  chars(strings);
  const shstr=data.length, names="\0.text\0.symtab\0.strtab\0.shstrtab\0";
  chars(names); align();
  const symtab=data.length;
  for(let i=0;i<4;i++) word(0);
  for (const [name,offset,size] of symbols) {
    word(name);word(offset);word(size);word(0x00010012); // global function, section 1
  }
  const shoff=data.length;
  function section(name,type,flags,at,size,link,info,alignment,entsize) {
    [names.indexOf(name),type,flags,0,at,size,link,info,alignment,entsize].forEach(word);
  }
  section("",0,0,0,0,0,0,0,0);
  section(".text",1,6,text,strtab-text,0,0,4,0);
  section(".symtab",2,0,symtab,shoff-symtab,3,1,4,16);
  section(".strtab",3,0,strtab,strings.length,0,0,1,0);
  section(".shstrtab",3,0,shstr,names.length,0,0,1,0);
  [0x7f,69,76,70,1,1,1].forEach((v,i)=>data[i]=v);
  put(16,1,2);put(18,8,2);put(20,1,4);put(32,shoff,4);put(36,0x1001,4);
  put(40,52,2);put(46,40,2);put(48,5,2);put(50,4,2);
  return data.map(n=>n.toString(16).padStart(2,"0")).join("");
}
function build(input) {
  const rows=validate(input,true),report=makeReport(rows),objects={};
  const units=groups(rows,unitName).map(([name,list])=>{
    const unit={name,metadata:metadata(list[0])};
    for(const field of ["target","base"]) {
      const path="objects/"+field+"/"+name+".o";
      unit[field+"_path"]=path;
      objects[path]=elf(list,field);
    }
    return unit;
  });
  const config={build_target:false,build_base:false,units,
                progress_categories:report.categories.map(({id,name})=>({id,name}))};
  return {objects,config,report,manifest:manifest()};
}
function dashboard(rows) {
  const m=measures(rows);
  const original=rows.filter(r=>r.previous==="exact" || r.previous==="different");
  const added=rows.filter(r=>r.previous==="added");
  const summary=original.length ? '<p>On the original '+original.length+
      ' functions, exact matches went from '+original.filter(r=>r.previous==="exact").length+
      ' to '+measures(original).matched_functions+'. Of the '+added.length+
      ' newly mapped functions, '+added.filter(r=>r.result==="exact").length+
      ' match. The expanded sample has '+(rows.length-m.matched_functions)+' unmatched functions.</p>' : '';
  const options=key=>[...new Set(rows.map(r=>r[key]))].sort().map(s=>'<option>'+s+'</option>').join('');
  const table=rows.map(r=>{
    const exact=r.result==="exact",same=!exact && r.size===r.built;
    const change=r.previous==="added"?"added":exact&&r.previous==="different"?"gain":"prior";
    const label=exact?'Exact':same?'Same size, different bytes':'Different size';
    return '<tr data-change="'+change+'" data-status="'+(exact?'exact':same?'same':'diff')+'"><td>'+r.function+'</td><td>'+r.unit+'</td><td>'+r.region+'</td><td>0x'+r.address+'</td><td>'+r.size+'</td><td>'+r.built+'</td><td>'+label+(change==="gain"?" · new match":change==="added"?" · newly mapped":"")+'</td></tr>';
  }).join('');
  const metrics=[
    [m.matched_functions+' / '+m.total_functions,'Functions matched',m.matched_functions_percent],
    [Number(m.matched_code).toLocaleString('en-US')+' / '+Number(m.total_code).toLocaleString('en-US'),'Bytes matched',m.matched_code_percent]
  ].map(([count,label,pct])=>'<article>'+label+'<strong>'+count+' <small>'+pct.toFixed(2)+'%</small></strong><div><i style="width:'+pct+'%"></i></div></article>').join('');
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SMT I · PSX matching sample</title>
<style>
*{box-sizing:border-box}body{background:#10161e;color:#edf3fb;max-width:1160px;margin:0 auto;padding:4vw 3vw;font:16px/1.5 system-ui,sans-serif}
header{color:#69e0c5;letter-spacing:.14em;font-size:13px;font-weight:bold}h1{font-size:clamp(28px,4vw,48px);line-height:1.12;margin:12px 0}p,article{color:#b9c8d9}
section,nav{display:flex;flex-wrap:wrap;gap:14px;margin:24px 0}article{flex:1 1 320px;background:#1c2633;border-radius:12px;padding:22px}
strong{display:block;color:white;font-size:clamp(23px,3vw,34px);font-weight:600}small{color:#69e0c5;font-size:18px;margin-left:8px}article div{margin-top:14px;background:#384553}i{display:block;height:6px;background:#69e0c5}
input,select,button{background:#1c2633;color:#f2f7ff;border:1px solid #4a5c70;border-radius:6px;font:inherit;padding:9px;max-width:100%}button{cursor:pointer}input{flex:auto}
main{max-height:64vh;overflow:auto;border:1px solid #354353;border-radius:8px}table{border-collapse:collapse;width:100%;white-space:nowrap;text-align:left;font-size:14px}
td,th{padding:10px;border-bottom:1px solid #293748}th{background:#202d3b;position:sticky;top:0}td:first-child,td:nth-child(4){font-family:Consolas,monospace}td:nth-child(4){color:#a6bdd3}tr:hover{background:#1d2833}
[data-status=exact] td:last-child{color:#69e0c5}[data-status=same] td:last-child{color:#ffcd7c}output{display:block;margin:10px 0;color:#b9c8d9}
</style><header>PLAYSTATION &nbsp; / &nbsp; ENGLISH v1.1 &nbsp; / &nbsp; SAMPLE</header>
<h1>Shin Megami Tensei I</h1><p>Only the functions tested here count toward these totals. Whole-game coverage is still unknown. Each match requires identical bytes across the entire function.</p>
<section>${metrics}</section>${summary}
<nav><input type="search" id="q" placeholder="Find a function or address" aria-label="Search functions and addresses">
<select id="u" aria-label="Subsystem"><option value="">All subsystems</option>${options('unit')}</select>
<select id="r" aria-label="Region"><option value="">All regions</option>${options('region')}</select>
<select id="s" aria-label="Result"><option value="">All results</option><option value="exact">Exact</option><option value="open">All unmatched</option><option value="same">Same size, different bytes</option><option value="diff">Different size</option></select>
<select id="change" aria-label="Change since previous sample"><option value="">All changes</option><option value="original">Original sample</option><option value="gain">New matches in original sample</option><option value="added">Newly mapped</option></select>
<button type="button" id="reset">Reset</button></nav>
<output id="count" aria-live="polite"></output>
<main tabindex="0"><table><thead><tr><th>Function</th><th>Subsystem</th><th>Region</th><th>Address</th><th>Original B</th><th>Built B</th><th>Result</th></tr></thead><tbody>${table}</tbody></table></main>
<p>Sizes are in bytes. Main is the resident program. OV numbers identify separately loaded overlays. The Japanese disc serves as a reference and adds no extra matches.</p>
<script>
const controls=['q','u','r','s','change'].map(id=>document.getElementById(id));
function filter(){
 const [q,u,r,s,change]=controls.map(x=>x.value.trim());let n=0,b=0,e=0,matched=0;
 for(const tr of document.querySelectorAll('tbody tr')){
  const t=[...tr.cells].map(c=>c.textContent),status=tr.dataset.status;
  const excluded=change==='original'?tr.dataset.change==='added':change&&tr.dataset.change!==change;
  tr.hidden=!!(excluded||(u&&t[1]!==u)||(r&&t[2]!==r)||(s==='open'?status==='exact':s&&status!==s)||!(t[0]+' '+t[3]).toLowerCase().includes(q.toLowerCase()));
  if(!tr.hidden){n++;b+=Number(t[4]);if(status==='exact'){e++;matched+=Number(t[4])}}
 }
 document.getElementById('count').textContent=n+' functions shown · '+e+' exact · '+matched.toLocaleString('en-US')+' / '+b.toLocaleString('en-US')+' bytes matched';
}
controls.forEach(x=>x.oninput=filter);
document.getElementById('reset').onclick=()=>{controls.forEach(x=>x.value='');filter()};filter();
</script></html>`;
}
function run(input) {
  const output=build(input);
  output.html=dashboard(validate(input,true));
  return output;
}
if (typeof module!=="undefined") {
  module.exports={build,validate,makeReport,manifest,dashboard,run};
  if (require.main===module) {
    const fs=require("node:fs");
    const rows=JSON.parse(fs.readFileSync(0,"utf8"));
    process.stdout.write(JSON.stringify(run(rows)));
  }
}
