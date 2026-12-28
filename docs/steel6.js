'use strict';
// Texture and directional contrast. Inputs must match the 400px inspection setup.
function steelFeatures(p){
 if(p.length!==400*400*4)throw Error('需要 400 × 400 像素的冷轧表面原始图块');
 let Y=new Int32Array(160000),f=[];
 function stats(x){x.sort((a,b)=>a-b);const m=x.reduce((s,t)=>s+t,0)/x.length;f.push(m,Math.sqrt(x.reduce((s,t)=>s+(t-m)**2,0)/x.length));for(const q of [0,.001,.01,.05,.2,.5,.8,.95,.99,.999,1])f.push(x[Math.floor(q*(x.length-1))]);}
 const a=[],b=[],c=[];
 for(let i=0;i<Y.length;i++){
    const j=i*4,r=p[j],g=p[j+1],z=p[j+2];Y[i]=(r+g*2+z)>>2;
    if(i%13===0){a.push(Y[i]);b.push(r-z);c.push(g-z)}
 }
 stats(a);stats(b);stats(c);
 for(let r of [1,4,16,48]){
  const x=[],y=[],l=[],d=[],mag=[],hist=Array(10).fill(0);
  for(let i=r;i<400-r;i+=5)for(let j=r;j<400-r;j+=5){
    const k=i*400+j,v=Y[k],m=r*400,dx=Y[k-r]-Y[k+r],dy=Y[k-m]-Y[k+m];
    x.push(Math.abs(dx));y.push(Math.abs(dy));mag.push(Math.hypot(dx,dy));
    l.push(4*v-Y[k-r]-Y[k+r]-Y[k-m]-Y[k+m]);
    d.push(Math.abs(Y[k-r-m]-Y[k+r+m])-Math.abs(Y[k-r+m]-Y[k+r-m]));
    const nbr=[-r,-r-m,-m,r-m,r,r+m,m,m-r].map(o=>Number(Y[k+o]>=v+2));
    let t=0;for(let q=0;q<8;q++)t+=nbr[q]!==nbr[(q+1)%8]?1:0;
    hist[t>2?9:nbr.reduce((a,b)=>a+b,0)]++
  }
  for(let h of [x,y,l,d,mag])stats(h);
  f.push(...hist.map(n=>n/x.length));
 }
 return f;
}
function classifySteel(f,m){
 const z=f.map((x,k)=>(x-m.mean[k])/m.scale[k]),scores=Array(7).fill(0);
 for(const t of m.net){
  let j=0;
  while(t[j].length===4){const [k,cut,a,b]=t[j];j=z[k]<=cut?a:b}
  for(let i=0;i<7;i++)scores[i]+=t[j][i]/m.net.length;
 }
 return {label:scores.indexOf(Math.max(...scores)),scores};
}
if(typeof module!=='undefined')module.exports={steelFeatures,classifySteel};
