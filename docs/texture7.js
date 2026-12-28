'use strict';
function detail7(p){
 const values=[],y=new Int32Array(160000);
 for(let i=0;i<y.length;i++)y[i]=(p[i*4]+2*p[i*4+1]+p[i*4+2])>>2;
 for(const width of [100,50]) {
  const features=[[],[],[],[]];
  for(let j=0;j<400;j+=width)for(let i=0;i<400;i+=width){
    let s=0,t=0,u=0,v=0,n=0;
    for(let b=j+2;b<j+width-2;b+=2)for(let a=i+2;a<i+width-2;a+=2){
      let k=b*400+a,w=y[k];s+=w;t+=w*w;u+=Math.abs(y[k-2]-y[k+2]);v+=Math.abs(y[k-800]-y[k+800]);n++;
    }
    [s/n,Math.sqrt(Math.max(0,t/n-(s/n)**2)),u/n,v/n].forEach((w,k)=>features[k].push(w));
  }
  for(const f of features){
    f.sort((a,b)=>a-b);
    for(const q of [0,.1,.25,.5,.75,.9,1])values.push(f[Math.floor(q*(f.length-1))]);
    values.push(f[f.length-1]-f[0]);
  }
 }
 return values;
}
function decide7(features,m) {
 const {scores,label}=classifySteel(features,m);
 const ordered=scores.slice().sort((a,b)=>b-a);
 const outside=features.reduce((n,w,i)=>n+Number(Math.abs((w-m.mean[i])/m.scale[i])>4),0);
 return {scores,label,unknown:outside>=18||ordered[0]<.45,conflict:ordered[0]-ordered[1]<.12,outside};
}
if(typeof module!=='undefined')module.exports={detail7};
