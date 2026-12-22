function shopQuote(x,scale,money,loose,worn,requested,mode){
 const buy=mode==='buy',unit=x[mode]*scale,owned=loose+worn;
 const lock=!buy && x.slot!==6 && !!(x.flags&256);
 const max=unit<=0?0:buy?Math.max(0,Math.min(99-owned,Math.floor(money/unit))):
    Math.min(lock?loose:owned,Math.ceil((999999-money)/unit));
 const total=unit*requested,after=buy?money-total:Math.min(999999,money+total);
 const remove=!buy && requested>loose;
 return {unit,max,total,after,remove,lock,loss:buy?0:money+total-after,
   ok:Number.isInteger(requested)&&requested>=1&&requested<=max};
}
