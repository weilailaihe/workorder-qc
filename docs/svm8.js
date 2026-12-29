'use strict';
function vote8(f,m){
 let z=f.map((v,j)=>Math.max(-5,Math.min(5,(v-m.mean[j])/m.sd[j])));
 const n=Math.max(.001,Math.hypot(...z));
 z=z.map(v=>Math.sign(v)*Math.abs(v/n)**m.power);
 const size=Math.hypot(...z)||1;
 z=z.map(v=>v/size);
 const kernels=m.support.map(row=>{
   let d=0;for(let i=0;i<z.length;i++)d+=(z[i]-row[i])**2;
   return Math.exp(-m.gamma*d);
 });
 const offsets=[0],votes=m.counts.map(()=>0);
 for(let c of m.counts)offsets.push(offsets.at(-1)+c);
 let k=0;
 for(let i=0;i<votes.length;i++)for(let j=i+1;j<votes.length;j++){
   let decision=m.intercept[k++];
   for(let t=offsets[i];t<offsets[i+1];t++)decision+=m.coef[j-1][t]*kernels[t];
   for(let t=offsets[j];t<offsets[j+1];t++)decision+=m.coef[i][t]*kernels[t];
   votes[decision>0?i:j]++;
 }
 let rank=votes.slice().sort((a,b)=>b-a);
 return {label:votes.indexOf(rank[0]),votes,uncertain:rank[0]-rank[1]<1}
}
if(typeof module!=='undefined')module.exports={vote8};
