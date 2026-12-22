// Offline smoke tests for the actual scripts and data in the single-file export.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
const source=fs.readFileSync('build/SMT1-Demon-Compendium.html','utf8')
const ids=[...source.matchAll(/ id="([\w-]+)"/g)].map(m=>m[1])
assert.equal(ids.length,new Set(ids).size)
const scripts=[...source.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1])
for(const s of scripts)new vm.Script(s)
function E(){return {
 value:'',style:{},dataset:{},options:[],children:[],clientHeight:100,offsetTop:0,
 get firstElementChild(){return this.children[0]},setAttribute(k,v){this[k]=v},
 add(o){this.options.push(o)},append(o){this.children.push(o)},addEventListener(e,fn){this[e]=fn},
 set textContent(v){this.text=String(v);this.children=[]},get textContent(){return this.text},
 click(){if(this.onclick)this.onclick();this.clicked=true},focus(){},dispatchEvent(e){this.event=e.type},scrollIntoView(){}
}}
const dom=Object.fromEntries(ids.map(id=>[id,E()]))
const env={document:{getElementById:id=>dom[id],createElement:E},Option:function(label,value){return {label,value}},Event}
const run=(needle,extra='')=>vm.runInNewContext(scripts.find(s=>s.includes(needle))+extra,env)
run('const [records,patterns')
dom.cId.options=Array.from({length:294},(_,value)=>({value}))
run('function connectBook()', '\nconnectBook()')
const b=k=>dom['book'+k],find=q=>{b('Search').value=q;b('Search').oninput()}
const choose=(k,v)=>{b(k).value=v;b(k).onchange()}
assert.equal(b('Found').text,'293 / 293')
assert.equal(b('Name').text,'Pixie')
assert.deepEqual(b('Vitals').children.map(x=>+x.children[1].text),[2,15,16])
assert.deepEqual(b('Derived').children.map(x=>+x.children[0].text),[7,9,7,9,10,9])
assert.deepEqual(b('Skills').children.map(x=>x.children[3].text),['25%','12.5%','0%'])
assert.match(b('Basic').text,/62\.5%/)
assert.match(b('JP').text,/ピクシー/)
b('Skills').children[1].children[1].children[0].click()
assert.equal(b('Search').value,'Dia')
assert.ok(b('List').children.length>1)
b('Clear').click()
for(const button of b('List').children){
 button.click()
 assert.equal(b('Affs').children.length,16)
 assert.equal(b('Stats').children.length,6)
 assert.equal(b('Skills').children.length,3)
 assert.equal(b('Name').text,button.children[1].children[0].text)
 assert.match(dom.dId.options[button.dataset.record].textContent,/Lv /)
}
for(const [term,name] of [['111','Jack Frost'],['Cerberus','Cerberus'],['274','Vishnu'],['ピクシー','Pixie']]){
 find(term);assert.equal(b('Name').text,name)
}
find('255');assert.equal(b('Detail').hidden,true)
b('Again').click()
choose('Pool','field');assert.equal(b('List').children.length,182)
choose('Pool','fiend');assert.equal(b('List').children.length,3)
choose('Pool','extra');assert.equal(b('List').children.length,38)
b('Clear').click();choose('Race','Fairy')
assert.equal(b('Name').text,'Pixie')
assert.ok(b('List').children.every(x=>x.children[1].children[1].text==='Fairy'))
b('Clear').click()
for(const o of b('Weak').options){
 choose('Weak',String(o.value))
 assert.ok(b('List').children.length>0)
 assert.equal(b('Affs').children[o.value].className,'weak')
}
b('Clear').click();choose('Sort','level')
const levels=b('List').children.map(x=>+x.children[2].text.slice(3))
assert.deepEqual(levels,levels.slice().sort((a,b)=>b-a))
find('113')
for(const [link,tab,field] of [['AI','aiBtn','dId'],['XP','combatBtn','cId'],['Rows','homeBtn','lookup']]){
 b(link).click();assert.equal(dom[tab].clicked,true);assert.equal(+dom[field].value,113)
 if(field!=='lookup')assert.equal(dom[field].event,'change')
}
assert.ok(dom.lookupBtn.clicked)
dom.dHurt.checked=true;dom.ai.input()
assert.equal(dom.dAction.text,'Spell 42 / Dia')
console.log('PASS  293 cards, Pixie stats and skills, EN/JP search, filters, sort, navigation requests and AI selection.')
