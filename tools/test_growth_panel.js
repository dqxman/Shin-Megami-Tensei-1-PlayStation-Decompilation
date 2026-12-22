// Run after test_growth.py and growth.py. No third-party dependencies.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('build/SMT1-Progression-Lab.html','utf8');
const ids=[...source.matchAll(/ id="([\w-]+)"/g)].map(m=>m[1]);
assert.equal(ids.length,new Set(ids).size);
const scripts=[...source.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
for(const s of scripts)new vm.Script(s);
const script=scripts.find(s=>s.includes('function connectInventory()'));
const db=JSON.parse(script.split('function connectInventory(){')[1].split('const db=')[1].split(/;\r?\n/)[0].trim());
function E(){return {value:'',style:{},dataset:{},options:[],children:[],clientHeight:90,offsetTop:0,
 get firstElementChild(){return this.children[0]},setAttribute(k,v){this[k]=v},add(o){this.options.push(o)},append(...o){this.children.push(...o)},
 set textContent(v){this.text=String(v);this.children=[]},get textContent(){return this.text},
 click(){if(this.disabled)return;if(this.onclick)this.onclick();this.clicked=true},dispatchEvent(e){this.event=e.type}}}
const dom=Object.fromEntries(ids.map(id=>[id,E()]));
const env={document:{getElementById:id=>dom[id],createElement:E},Option:function(label,value){return {label,value}},Event};
const g=scripts.find(t=>t.includes('function connectGrowth('));
const data=JSON.parse(g.split('const db=')[1].split(/;\r?\n/)[0]);
const [floors,spells,vectors,menus,grants]=JSON.parse(fs.readFileSync('build/growth-verified.json','utf8'));
const growth=vm.runInNewContext(g+'\ngrowthEngine',{})(data);
const gear=vm.runInNewContext(script+'\ngearEngine',{})(db);
assert.deepEqual(data.floors,floors);
for(const [i,t] of floors.entries()){
 assert.equal(growth.level(t),i+1);assert.equal(growth.level(t-1),Math.max(1,i));
}
for(const [i,lv,intel,mag,n] of spells)assert.equal(growth.known(i,lv,intel,mag).n,n);
for(const [i,start,row] of vectors)row.forEach((v,j)=>assert.equal(growth.reward(data.enemies[i],start+j),v));
for(const [i,k,key,v,p,left,after,hp,mp] of menus){
 const base=Array(6).fill(5),a=base.slice();a[k]=v;
 const dir=[5,13].includes(key)?1:[7,14].includes(key)?-1:0;
 assert.equal(growth.adjust(base,a,p,k,dir),left);assert.equal(a[k],after);
 const stats=gear.derive(Array(7).fill(-1),a,17,i,0);
 assert.equal(stats.values[0],hp);assert.equal(stats.values[1],mp);
}
for(const [base,delta,h,z,xp,lv] of grants){
 const r=growth.grant(base,delta,h&0x4000,z);assert.equal(r.total,xp);assert.equal(r.lv,lv);
}
console.log('PASS 99 thresholds,',spells.length,'spell counts,',vectors.length*4,'rewards,',menus.length,'inputs and',grants.length,'results');
const shop=scripts.find(t=>t.includes('function connectShops('));
const refresh=vm.runInNewContext(script+'\n'+shop+'\n'+g+'\nconst inv=connectInventory();connectShops(inv);connectGrowth(inv)',env);
const e=k=>dom['xp'+k],click=k=>e(k).click(),change=(k,v)=>{e(k).value=v;e(k).onchange()};
const inc=k=>e('Stats').children[k].children[3].click(),dec=k=>e('Stats').children[k].children[1].click();
assert.equal(e('Enemy').options.length,293);assert.equal(e('Curve').children.length,99);
assert.equal(e('Gain').text,'+48');assert.equal(e('Points').text,'2 points earned');
click('Magic');inc(2);inc(2);assert.equal(e('Spells').children.at(-1).text,'+ Mapper');
dec(2);assert.equal(e('Spells').children.length,1);click('Undo');assert.equal(e('Left').text,'2 points left');
click('Max');assert.equal(e('Pct').text,'100%');assert.equal(e('Points').text,'1 point earned');
for(const state of ['absent','out']){change('State',state);assert.equal(e('Gain').text,'+0')}
click('Hero');inc(0);inc(2);click('Keep');assert.equal(e('Start').value,3);assert.equal(e('XP').value,48);
click('Load');assert.equal(e('Start').value,20);assert(e('Apply').disabled);
inc(3);assert(!e('Apply').disabled);click('Apply');assert.equal(dom.invLevel.value,21);
assert.equal(dom.invBase.children[3].children[0].value,11);
assert.equal(dom.shCash.value,25000);
click('Load');inc(1);dom.invLevel.value=24;dom.invLevel.onchange();refresh();assert(e('Apply').disabled);
change('XP',99999999);assert.equal(e('XP').value,9999999);
change('Start',1);change('Source','enemy');change('Enemy',0);change('Qty',8);
assert(e('Keep').disabled);click('Map');assert.equal(dom.query.value,'8004BB3C');
console.log('PASS level changes, spell preview, undo, cap, next battle, transfer, stale import guard and map');
