/* 10,000 unique acquisition events, 3 readings per part, interleaved lines. */
function volumeExample(base){
 const o=structuredClone(base),row=o.rows[0];
 o.rows=Array.from({length:10000},(_,j)=>{
  const part=Math.floor(j/3),lot='Y'+(72-Math.floor(part/14));
  const gauge=part%8===0||part%8===3?'G6':'G'+(part%4+1);
  const value=(20008+((part*7+j)%14))/1000;
  return {...row,point:'M0'+(1+j%3),time:j+1,source:'EV'+(100000+j),lot:'L'+(2000+Math.floor(part/56)),gauge,part:'P-'+String(part+1).padStart(4,'0'),value,copy:value,report:value,event:value}
 });
 o.lot='L2000';o.part='P-0001';o.id='DEMO-10000';o.alert={gauge:'G6',from:1,to:504};
 for(const n of o.notes){n.lot=n.seq===30?'L1999':o.lot;n.part=o.part}
 return o
}
if(typeof module!=='undefined')module.exports=volumeExample;