function gearEngine(db){
 const items=db.items,clamp=(v,max=99)=>Math.max(0,Math.min(max,Math.trunc(Number(v)||0)));
 const allowed=(d,sex,align)=>d.slot>=0&&(d.sex==='Either'||sex===d.sex)&&(d.align==='Any'||d.align===align);
 const affinity=n=>n===0?'Null':n<=8?(n*12.5)+'%':n<=12?((n-6)*50)+'%':['Half reflect','Reflect','Absorb'][n-13];
 function derive(eq,base,level,profile,back){
  const all=eq.map(id=>items[id]),armor=all.slice(2,6).filter(Boolean);
  const stats=base.map((s,j)=>Math.min(40,all.reduce((v,i)=>v+(i?i.bonus[j]:0),s)));
  const [str,int,mag,vit,agi,luck]=stats,[blade,gun,,,,,ammo]=all;
  // MIPS compares the remainder with floor(divisor/2), including for the divisor 5.
  const round=(x,n)=>Math.floor(x/n)+(x%n>=Math.floor(n/2)?1:0);
  const hp=Math.min(999,round(round(str,2)+vit,profile===1?5:4)*(level+1)+(profile===1?12:14));
  const mp=profile?Math.min(999,round(round(mag,2)+int,8)*(level+4)+4):0;
  const hit=round(str,4)+agi+round(luck,4);
  const sa=blade?str+blade.power:0;
  let sh=blade?hit+blade.aim:0,ga=0,gh=0;
  if(gun&&(ammo||gun.id===78||gun.id===79)){
   ga=gun.power+(ammo?ammo.power:0);gh=hit+gun.aim;
   if(!ammo)gh=Math.floor(gh*7/8);
  }
  let def=round(vit+agi,2),eva=agi+round(int,4)+round(luck,4);
  for(const x of armor){def+=x.power;eva+=x.aim}
  if(back){sh=sh*7>>3;gh=gh*7>>3;def=def*9>>3;eva=eva*9>>3}
  const aff=db.cols.map((_,j)=>{
   let best=1000;
   for(const x of armor){const v=x.aff[j];if(v>=13)return v;best=Math.min(v,best)}
   return best===1000?8:best;
  });
  return {stats,values:[hp,mp,sa,sh,ga,gh,def,eva,mag+round(int,8),int+round(mag,8)],aff};
 }
 return {derive,allowed,affinity,clamp};
}
