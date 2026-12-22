// Run after building the HTML and running test_fusion.py.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('build/SMT1-Fusion-Lab.html','utf8');
const ids=[...source.matchAll(/ id="([\w-]+)"/g)].map(m=>m[1]);
assert.equal(ids.length,new Set(ids).size);
const scripts=[...source.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
for(const s of scripts)new vm.Script(s);
const script=scripts.find(s=>s.includes('function connectFusion()'));
assert.ok(scripts.at(-1).includes('connectFusion();'));
const db=JSON.parse(script.split('const db=')[1].split(/;\r?\n/)[0].trim());
const engine=vm.runInNewContext(script+'\nfusionEngine',{})(db);
const quick=process.argv.includes('--quick');
const tests=JSON.parse(fs.readFileSync('build/fusion-'+(quick?'quick':'verified')+'.json','utf8'));
for(const [x,y,z,b,r,id,p,d] of tests){
 const ids=z<0?[x,y]:[x,y,z],a=engine.preview(ids,b,r);
 assert.deepEqual([a.id,a.packed,a.draws],[id,p,d],JSON.stringify({ids,b,r,a}));
}
console.log('PASS ',tests.length,'previews matched by ID, packed type and draw count.');
function E(){return {
 value:'',options:[],children:[],style:{},dataset:{},clientHeight:90,offsetTop:0,
 add(o){this.options.push(o)},append(...o){this.children.push(...o)},click(){if(this.onclick)this.onclick();this.clicked=true},
 set textContent(v){this.text=String(v);this.children=[]},get textContent(){return this.text},
 setAttribute(k,v){this[k]=v},get firstElementChild(){return this.children[0]},
 dispatchEvent(e){this.event=e.type},scrollIntoView(){},focus(){}
}}
const dom=Object.fromEntries(ids.map(id=>[id,E()]));
const env={document:{getElementById:id=>dom[id],createElement:E,createTextNode:String},Option:function(label,value){return {label,value}},Event};
vm.runInNewContext(scripts.find(s=>s.includes('function connectBook()'))+'\nconnectBook()',env);
vm.runInNewContext(script+'\nconnectFusion()',env);
const f=k=>dom['fx'+k],expect=name=>assert.equal(f('Name').text,name);
expect('Ame-no-Uzume');
assert.equal(f('A').options.length,256);
assert.ok(f('Recipes').children.length);
f('Recipes').children[0].click();expect('Shiva');
f('Open').click();assert.equal(dom.bookName.text,'Shiva');
f('Dog').click();expect('Cerberus');
f('Shift').click();expect('Oberon');
f('Triple').click();expect('Uriel');
f('Map').click();assert.equal(dom.mod.value,'OV2');assert.equal(dom.query.value,'8011D68C');
f('Off').click();expect('No fusion');
assert.ok(f('Steps').children.some(x=>x.text.includes('197')));
f('On').click();expect('Uriel');
f('Random').click();expect('Brownie');
f('Roll').value=31;f('Roll').oninput();f('Roll').onchange();assert.notEqual(f('Name').text,'Brownie');
f('Reset').click();f('Swap').click();expect('Ame-no-Uzume');
f('A').value=f('B').value;f('A').onchange();expect('Repeated ingredient');
f('Reset').click();f('Three').click();assert.equal(f('Third').hidden,false);
f('Two').click();expect('Ame-no-Uzume');
f('Goal').value=245;f('Goal').onchange();assert.equal(f('Recipes').children.length,50);
f('More').click();assert.equal(f('Recipes').children.length,100);
f('Recipes').children[70].click();expect('Slime');
console.log('PASS  Presets, map request, compendium lookup, roll, flags and reverse lookup.');
if(process.argv.includes('--sweep')){
 const all=db.units.map(x=>x.id).filter(x=>x!==255);
 let n=0;
 for(const i of all)for(const j of all)if(j>i)for(const k of all)if(k>j){
  const {id}=engine.preview([i,j,k],127,42,false);
  assert.ok(Number.isInteger(id)&&id>=0&&id<=255);n++;
 }
 console.log('PASS ',n,'unordered triples returned in-range IDs. Range check only.');
}
