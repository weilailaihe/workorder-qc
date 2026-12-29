'use strict';
// The classifier uses the same clipped and normalized features as scripts/steel72.py.
function kernelVote72(f,m){
 const z=f.map((x,j)=>Math.max(-5,Math.min(5,(x-m.mean[j])/m.sd[j])));
 const norm=Math.max(.001,Math.hypot(...z));
 const p=Array(7).fill(0);
 for(let j=0;j<z.length;j++)z[j]/=norm;
 let nearest=0;
 for(let i=0;i<m.basis.length;i++){
  const row=m.basis[i];let d=0;
  for(let j=0;j<z.length;j++){const delta=z[j]-row[j];d+=delta*delta}
  const k=Math.exp(-m.gamma*d);
  nearest=Math.max(k,nearest);
  for(let j=0;j<7;j++)p[j]+=m.weight[i][j]*k;
 }
 const ranked=p.slice().sort((a,b)=>b-a),margin=ranked[0]-ranked[1];
 return {label:p.indexOf(ranked[0]),margin,uncertain:margin<.20||nearest<.55};
}
if(typeof module!=='undefined')module.exports={kernelVote72};
