// Run after test_shops.py and shops.py. No third-party dependencies.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('build/SMT1-Shop-Lab.html','utf8');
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
const s=scripts.find(t=>t.includes('function connectShops('));
const [stock,cases]=JSON.parse(fs.readFileSync('build/shops-verified.json','utf8'));
const quote=vm.runInNewContext(s+'\nshopQuote',{});
for(const [id,mul,cash,count,q,mode,result] of cases){
 const r=quote(db.items[id],mul,cash,count,0,q,mode);
 assert.equal(mode==='sell'?r.max:+r.ok,result);
}
console.log('PASS',cases.length,'price and sale limit cases against original instructions');
const refresh=vm.runInNewContext(script+'\n'+s+'\nconnectShops(connectInventory())',env);
const f=k=>dom['sh'+k],click=k=>f(k).click(),change=(k,v)=>{f(k).value=v;f(k).onchange()};
const confirm=()=>{f('Confirm').checked=true;f('Confirm').onchange()};
const find=q=>{f('Find').value=q;f('Find').oninput()};
for(const [j,list] of stock.entries()){
 change('Stock',j);assert.equal(f('List').children.length,list.length);
 for(const [k,id] of list.entries()){
  f('List').children[k].click();assert.equal(f('Id').text,'ID '+id);
  assert.equal(f('Item').text,db.items[id].name);
 }
}
click('Demo');assert.equal(f('After').text,'15,000');click('Go');
assert.equal(f('Cash').value,15000);click('Inspect');assert.equal(dom.invName.text,'Fire Guard');
assert.equal(dom.invQty.value,1);dom.invEquip.click();refresh();
assert.equal(dom.invAff.children[2].children[0].text,'25%');
click('Sell');assert(f('Go').disabled);confirm();click('Go');
assert.equal(f('Cash').value,20000);assert.equal(dom.invAff.children[2].children[0].text,'100%');
click('Near');assert.equal(f('Limit').text,'1');assert(f('Go').disabled);confirm();click('Go');
assert.equal(f('Cash').value,999999);assert(f('Go').disabled);
click('Worn');assert(f('Go').disabled);confirm();click('Go');assert.equal(f('Cash').value,25700);
click('Demo');find('176');assert.equal(f('Item').text,'Medicine');change('Qty',3);click('Go');
assert.equal(f('Cash').value,23800);change('Scale',10);assert.equal(f('Unit').text,'40');
change('Cash',39);assert(f('Go').disabled);change('Cash',40);click('Go');assert.equal(f('Cash').value,0);
find('zzzzz');assert(f('Detail').hidden);click('Clear');assert(!f('Detail').hidden);
click('Demo');find(db.items[122].jp);assert.equal(f('Item').text,'Fire Guard');
click('Inspect');dom.invEquip.click();dom.invQty.value=98;dom.invQty.onchange();refresh();
assert.equal(f('Limit').text,'0');assert(f('Go').disabled);
assert(quote(db.items[22],100,0,0,1,1,'sell').lock);
assert(!quote(db.items[84],100,0,0,1,1,'sell').lock);
click('Map');assert.equal(dom.query.value,'8011D668');assert.equal(dom.mod.value,'OV4');
console.log('PASS all 262 stock entries, shared bag, equipment, search, partial proceeds, affordability and stack limits');
