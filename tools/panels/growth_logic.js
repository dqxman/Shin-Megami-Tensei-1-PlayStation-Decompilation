function growthEngine(db){
 const {floors,spells}=db;
 function level(x){let i=1;while(i<99&&x>=floors[i])i++;return i}
 function reward(enemy,lv){
  const base=enemy.lv*4,c=enemy.code,d=enemy.lv-lv;
  let exp=c<8?base*c:Math.floor(base/8)*(c-7);
  if(d>0)exp*=2**Math.min(5,Math.floor(d/4));
  else if(d<=-4)exp=Math.floor(exp/Math.floor(-d/4));
  return Math.max(1,exp);
 }
 function grant(start,amount,marked=true,status=0){
  const total=Math.min(9999999,start+(marked&&!(status&0xc000)?amount:0));
  const lv=level(total);
  return {total,lv,points:lv-level(start)};
 }
 function known(role,lv,intel,mag){
  const score=2*lv+Math.ceil(intel/2)+mag;
  const row=spells[role],n=Math.min(row.length,Math.floor(score/8));
  return {n,list:row.slice(0,n),next:row[n],gap:8*(n+1)-score};
 }
 function adjust(base,stats,left,index,dir){
  if(dir>0&&left>0&&stats[index]<40){stats[index]++;return left-1}
  if(dir<0&&stats[index]>base[index]){stats[index]--;return left+1}
  return left;
 }
 return {level,reward,grant,known,adjust};
}
