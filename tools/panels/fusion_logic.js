// Independent preview evaluator. Game tables are injected when the HTML is built.
function fusionEngine(db){
 const {t,races,start,group}=db, U=Object.fromEntries(db.units.map(d=>[d.id,d]));
 const race=x=>U[x].r, level=x=>U[x].lv, name=x=>x===255?'No fusion':U[x].name, cat=x=>group[race(x)];
 const flags=[28,71,119,197,201,202,208];
 const rank=(x,n)=>{
  const r=race(x),a=start[r],b=start[r+1],v=x+n;
  return v<a?v+b-a:v>=b?v-b+a:v;
 };
 const shift=(e,x)=>{
  const z=t[1][4*race(x)+((e-62)>>1)];
  return db.changes[(e%2?z:z>>4)&15];
 };
 const pick=(r,v,cap=true)=>{
  for(let i=start[r+1]-1;i>=start[r];i--)if(level(i)>=(v>>>0))return i;
  return cap?start[r]:255;
 };
 function preview(ids,bits=0,roll=0,verbose=true){
  let kind=0,draws=0;
  const steps=[],say=s=>{if(verbose)steps.push(s)};
  const draw=()=>draws++?113:roll;
  const ok=(g,x)=>{
   const f=g[x];
   if(f===undefined)return true;
   const pass=f!==0 && !!(bits&(1<<flags.indexOf(f)));
   say(name(x)+(f?' requires flag '+f+' ('+(pass?'on':'off')+').':' is blocked by the restriction table.'));
   return pass;
  };
  const fixed=a=>{
   const row=db.recipes[a.length-2];
   if(!row.slice(0,-1).every(x=>a.includes(x)))return null;
   const x=row.at(-1);say('Fixed recipe for '+name(x)+'.');return x;
  };
  function reject(){kind=6;return 255}
  function slime(){say('The fallback is Slime.');return 245}
  function search(r,min){
   const k=pick(r,min);
   say('Search '+races[r]+' at level '+min+' or higher. '+(level(k)<min?'The threshold exceeds this race, so use its first record. ':'')+name(k)+' is level '+level(k)+'.');
   return k;
  }
  function best(list,min){
   let result=255;
   for(const r of list){
    if(r===255)break;
    const k=pick(r,min,false);
    if(k!==255&&(result===255||level(k)<level(result)))result=k;
   }
   say('Search across the group for the lowest qualifying level, starting at '+min+'.');
   return result===255?reject():result;
  }
  function dark(x,y){
   const a=race(x),b=race(y),sum=level(x)+level(y);
   if(x===245||y===245){
    say('Slime normally returns the other ingredient.');
    return [23,24].some(i=>i===a||i===b)?reject():x===245?y:x;
   }
   if(a>=25&&b>=25){
    say('Both races use the dark fusion rules.');
    if(a!==b)return rank(level(x)<level(y)?y:x,1);
    const r=db.dark[a-25];
    return r===255?rank(Math.min(x,y),1):search(r,Math.floor(sum/2)+2);
   }
   if(a<25)[x,y]=[y,x];
   const lower=level(x)<level(y),divisor=lower?7:3;
   say('Mixed dark fusion checks whether '+sum+' is divisible by '+divisor+'.');
   return sum%divisor?slime():rank(lower?y:x,-1);
  }
  function pair(x,y){
   const ids=[x,y],a=race(x),b=race(y);
   let z;
   if(ids.includes(308)){say('Pascal selects Cerberus.');kind=0;z=139}
   else{
    if(!ids.every(i=>ok(db.input,i)))return reject();
    const special=fixed(ids);
    if(special!==null)return special;
    if(a>=25||b>=25){
     z=dark(x,y);if(ids.includes(245))return z;
    }else{
     const mid=Math.floor((level(x)+level(y))/2),code=t[0][25*a+b];
     say(races[a]+' × '+races[b]+' selects matrix code 0x'+code.toString(16).padStart(2,'0').toUpperCase()+'.');
     if(code===255)return reject();
     if(code===64)z=best(db.pool.slice(4*cat(x),4*cat(x)+4),mid+3);
     else if(code===65){
      if(a!==10)[x,y]=[y,x];
      const n=shift(x,y);
      say(name(x)+' changes the position within '+races[race(y)]+' by '+(n>0?'+':'')+n+'.');
      if(!n)return reject();
      kind=n===-1?2:n===-2?3:4;z=rank(y,n);
     }else if(code===66){z=t[2][8*(x-62)+y-62];say('Use the two-element table.')}
     else if(code===67||code===68){
      const n=draw()&31;
      say('The low five bits of the roll add '+n+' to half the partner level, rounded down.');
      kind=5;z=best(db.human[code-67],Math.floor(level(a===code-44?y:x)/2)+n);
     }else if(code&128){z=62+(code&15);say('The matrix selects an element directly.')}
     else{say('Average level rounded down is '+mid+'. Add two.');z=search(code,mid+2)}
    }
    if(!ok(db.output,z))return reject();
   }
   return ids.includes(z)?slime():z;
  }
  function chain(x,y,c){
   const k=pair(x,y);
   if(k===255)return reject();
   say('The intermediate result is '+name(k)+'. Combine it with '+name(c)+'.');
   const z=pair(k,c);
   return z===255?reject():rank(z,-1);
  }
  function combine(a){
   const n=a.filter(i=>race(i)===10).length;
   if(n===1||n===2){
    const i=a.findIndex(x=>(race(x)===10)===(n===1));
    [a[i],a[2]]=[a[2],a[i]];
    const [x,y,c]=a;
    if(n===1){
     say('Set aside '+name(c)+' and combine the other ingredients.');
     const k=pair(x,y);if(k===255)return reject();
     const z=rank(k,-1);
     return z===c?slime():pair(z,c);
    }
    if(db.mates[x-62]===y){
     if(race(c)>=25)return reject();
     const v=shift(x,c)+shift(y,c);
     say('Paired elements give a combined shift code of '+v+'.');
     return v===0?slime():rank(c,~v);
    }
    say('Combine the two elements first and subtract one from the intermediate ID.');
    return pair(pair(x,y)-1,c);
   }
   a.sort((x,y)=>level(x)-level(y)||race(y)-race(x));
   const [x,y,c]=a;
   say('Order by level, breaking ties by race number. The order is '+a.map(name).join(', ')+'.');
   if(n===3){
    if(x<66||c>=66){
     const b=x<66?62:66,q=t[b===62?5:6];
     say('All three belong to the same elemental quartet.');
     return q[16+q[4*(x-b)+y-b]*4+c-b];
    }
    return y<66?chain(c,y,x):chain(x,y,c);
   }
   const A=cat(x),B=cat(y),C=cat(c);
   if(A>=8||B>=8)return slime();
   const k=t[3][8*A+B];
   if(k===255)return chain(x,y,c);
   if(C>=8)return slime();
   const r=t[4][22*C+k];
   if(r===255){
    kind=5;let v=draw();
    if(v<70||v>=175||!ok(db.output,v))v=draw();
    say('The random branch accepts IDs 70–174. This simulation uses 113 for a retry.');
    return v;
   }
   const add=8-4*a.filter(i=>race(i)>=25).length;
   say('The three group codes select '+races[r]+'. The adjustment to the average level is '+add+'.');
   return search(r,Math.floor(a.reduce((s,i)=>s+level(i),0)/3)+add);
  }
  function triple(){
   let z;
   if(ids.includes(308)){say('Pascal selects Cerberus.');z=139}
   else{
    if(!ids.every(i=>ok(db.input,i)))return reject();
    if(ids.every(i=>race(i)===33)){say('Three Undead select Corpse unless already present.');return ids.includes(236)?slime():236}
    z=fixed(ids);
    if(z===null){
     if(ids.some(i=>cat(i)>=9)){say('An ingredient belongs to a group numbered 9 or higher.');return slime()}
     z=combine(ids.slice());
    }
   }
   if(ids.includes(z))z=slime();
   return ok(db.output,z)?z:reject();
  }
  const id=ids.length===2?pair(...ids):triple();
  if(!(ids.length===2&&kind>=2&&kind<=4)&&kind!==5&&kind!==6)kind=race(id)>=25?7:race(id)===10?1:0;
  const v=U[id].band;
  return {id,kind,packed:kind+16*(v<112?0:v<144?1:2),steps,draws};
 }
 return {U,flags,preview};
}
