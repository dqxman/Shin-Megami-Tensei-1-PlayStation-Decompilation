// Run after test_inventory.py and inventory.py. No third-party dependencies.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('build/SMT1-Inventory-Lab.html','utf8');
const ids=[...source.matchAll(/ id="([\w-]+)"/g)].map(m=>m[1]);
assert.equal(ids.length,new Set(ids).size);
const scripts=[...source.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
for(const s of scripts)new vm.Script(s);
const script=scripts.find(s=>s.includes('function connectInventory()'));
const db=JSON.parse(script.split('function connectInventory(){')[1].split('const db=')[1].split(/;\r?\n/)[0].trim());
const gear=vm.runInNewContext(script+'\ngearEngine',{})(db);
const [cases,matrix]=JSON.parse(fs.readFileSync('build/inventory-verified.json','utf8'));
for(const [eq,stats,level,profile,back,x,y,z] of cases)
 assert.deepEqual(JSON.parse(JSON.stringify(gear.derive(eq,stats,level,profile,back))),{stats:x,values:y,aff:z});
matrix.forEach((arr,i)=>arr.forEach((want,j)=>assert.equal(+gear.allowed(db.items[j],i<3?'Male':'Female',['Law','Neutral','Chaos'][i%3]),+want)));
console.log('PASS',cases.length,'loadouts and',matrix.flat().length,'eligibility checks against MIPS');
function E(){return {value:'',style:{},dataset:{},options:[],children:[],clientHeight:90,offsetTop:0,
 get firstElementChild(){return this.children[0]},setAttribute(k,v){this[k]=v},add(o){this.options.push(o)},append(...o){this.children.push(...o)},
 set textContent(v){this.text=String(v);this.children=[]},get textContent(){return this.text},
 click(){if(this.disabled)return;if(this.onclick)this.onclick();this.clicked=true},dispatchEvent(e){this.event=e.type}}}
const dom=Object.fromEntries(ids.map(id=>[id,E()]));
const env={document:{getElementById:id=>dom[id],createElement:E},Option:function(label,value){return {label,value}},Event};
vm.runInNewContext(script+'\nconnectInventory()',env);
const f=k=>dom['inv'+k],find=q=>{f('Find').value=q;f('Find').oninput()},change=(k,v)=>{f(k).value=v;f(k).onchange()};
const val=(k,i)=>f(k).children[i].children.at(-1).text,click=k=>f(k).click();
assert.equal(f('Count').text,'256 / 256');
assert.equal(f('Name').text,'Fire Guard');
assert.equal(val('Stats',6),'15');assert.equal(val('Aff',2),'100%');
click('Equip');assert.equal(val('Stats',6),'28');assert.equal(val('Aff',2),'25%');
assert.equal(+f('Qty').value,0);
change('Qty',105);assert.equal(+f('Qty').value,99);
click('Equip');assert.match(f('Notice').text,/Free/);assert.equal(val('Stats',6),'28');
click('Strip');assert.match(f('Message').text,/Free/);assert.equal(val('Stats',6),'28');
change('Qty',-2);click('Equip');assert.equal(+f('Qty').value,1);
click('Gun');assert.equal(val('Stats',4),'20');click('Equip');assert.equal(val('Stats',4),'0');
click('Rare');assert.equal(val('Stats',4),'162');click('Equip');assert.equal(val('Stats',4),'160');assert.equal(val('Stats',5),'40');
change('Align','Chaos');assert.equal(val('Stats',4),'0');
click('Heal');assert.equal(f('Name').text,'Magic Stone');assert(f('Action').hidden);
for(const x of db.items){find(String(x.id));assert.equal(f('Name').text,x.name);assert.equal(f('Card').hidden,false)}
find('魔石');assert.equal(f('Name').text,'Magic Stone');
find('fire guard');assert.equal(f('Name').text,'Fire Guard');
find('xyz-no-such-item');assert(f('Card').hidden);click('Again');assert(!f('Card').hidden);
click('Reset');change('Pool','on');assert.equal(f('Count').text,'6 / 256');
click('Strip');assert.equal(f('Count').text,'0 / 256');
click('Reset');f('Slots').children[6].click();assert.equal(f('Count').text,'16 / 256');
click('Map');assert.equal(dom.query.value,'8004B3B8');assert.equal(dom.query.event,'input');
console.log('PASS all 256 item cards, bilingual search, equipment, bag limits, examples, filters and map link in a simulated DOM');
