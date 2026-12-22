const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const source=fs.readFileSync('build/SMT1-Enemy-AI-and-Talk.html','utf8')
const ids=[...source.matchAll(/ id="([\w-]+)"/g)].map(m=>m[1])
assert.equal(ids.length,new Set(ids).size)
const scripts=[...source.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1])
for(const s of scripts)new vm.Script(s)
const E=()=>({style:{},children:[],add(o){this.children.push(o)},append(o){this.children.push(o)},addEventListener(e,fn){this[e]=fn},set textContent(v){this.text=v;this.children=[]}})
const dom=Object.fromEntries(ids.map(id=>[id,E()]))
const env={document:{getElementById:id=>dom[id],createElement:E},Option:function(label,value){return {label,value}}}
vm.runInNewContext(scripts.find(s=>s.includes('const [records,patterns')),env)
const ui=key=>dom['d'+key],render=()=>dom.ai.input(),reset=()=>ui('Reset').onclick()
assert.equal(ui('Action').text,'Basic attack')
assert.equal(ui('Trade').text,'113 money')
assert.equal(ui('AResult').text,'25% jump')
assert.equal(ui('BResult').text,'75% jump')
ui('Hurt').checked=true;render()
assert.equal(ui('Action').text,'Spell 42')
assert.deepEqual(ui('Odds').children.map(e=>e.text),['Basic attack','160/256','62.5%','Spell 28','64/256','25%','Spell 42','32/256','12.5%'])
ui('Block').checked=true;render();assert.equal(ui('Action').text,'Basic attack')
ui('Have').checked=false;render();assert.match(ui('TradeWhy').text,/fails/)
ui('Double').checked=true;render();assert.equal(ui('Trade').text,'226 money')
ui('Direction').selectedIndex=1;render();assert.equal(ui('Trade').text,'163 money')
reset()
ui('Id').value=247;render();assert.equal(ui('Action').text,'Skill 117')
ui('Cycle').selectedIndex=1;render();assert.equal(ui('Action').text,'Basic attack')
reset()
for(let m=0;m<3;m++)for(let x=0;x<32;x++){
 ui('Mode').selectedIndex=m;ui('A').value=ui('B').value=x;render()
 let a=0,b=0
 for(let j=0;j<8;j++){
  const off=m==2?j:j%4
  a+=Number(x<[6,10,14][m]+off)
  b+=Number(x<=[7,13,16][m]+off)
 }
 assert.equal(ui('AResult').text,12.5*a+'% jump')
 assert.equal(ui('BResult').text,12.5*b+'% jump')
}
for(let i=0;i<294;i++)for(let m=0;m<2;m++)for(let r of [0,32,95,159,191,224,255]){
 ui('Id').value=i;ui('Direction').selectedIndex=m;ui('Roll').value=ui('TypeRoll').value=r;render()
 assert.equal(ui('Bars').children.reduce((s,e)=>s+e.style.flex,0),256)
 for(const key of ['Action','Why','Trade','TradeWhy'])assert.doesNotMatch(ui(key).text,/NaN|undefined/)
}
console.log('PASS all scripts parsed, IDs unique, defaults and branches, 192 score scenarios, 4116 record scenarios')
