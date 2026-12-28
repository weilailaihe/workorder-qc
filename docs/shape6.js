'use strict';
// Physical profile of the exposed copper. Favor separation and dispersion over jacket color.
function shapeFeatures(p,w,h){
 if(h<w*1.6||h>22*w||p.length!==w*h*4||w<36||h<150)throw Error('请上传裸铜朝上、护套在下的竖向近照');
 const lines=[];
 for(let y=0;y<h*.78;y+=2){
    let xs=[],a=0,trans=0,prev=0;
    for(let x=1;x<w-1;x++){
      const i=4*(w*y+x),r=p[i],g=p[i+1],b=p[i+2],s=(r-b)/(r+b+6);
      const yes=+(s>.046 && r-g>4 && r>45);
      if(yes){xs.push(x);a+=s}
      trans+=Math.abs(prev-yes);prev=yes;
    }
    const n=xs.length,span=n?xs[n-1]-xs[0]+1:0;
    let gap=0;for(let i=1;i<n;i++)gap=Math.max(gap,xs[i]-xs[i-1]-1);
    lines.push([n,span,gap,span-n,trans,n?a/n:0,n?(xs[0]+xs[n-1])/2:w/2]);
 }
 const quant=(a,p)=>a.slice().sort((a,b)=>a-b)[Math.floor(p*(a.length-1))]||0;
 const widths=lines.map(l=>l[0]),peak=Math.max(8,quant(widths,.77)),start=widths.findIndex(n=>n>peak*.45);
 const edge=widths.findIndex(n=>n>=2),f=[];
 const data=lines.slice(Math.max(0,start),Math.max(0,start)+Math.floor(h*.19));
 const slope=(data.at(-1)[6]-data[0][6])/data.length;
 f.push((start-edge)/h,lines.slice(0,start).filter(r=>r[0]>=2).length/h,lines.slice(0,start).filter(r=>r[0]>peak*.13).length/h);
 for(let k=0;k<7;k++){
   const v=data.map((l,i)=>k<4?l[k]/peak:k===6?(l[k]-data[0][6]-slope*i)/peak:l[k]);
   for(let q of [0,.05,.25,.5,.75,.95,1])f.push(quant(v,q));
   for(let j of [1,5,15]){
      const delta=v.slice(j).map((x,i)=>Math.abs(v[i]-x));
      f.push(quant(delta,.85),quant(delta,.99),quant(delta,1));
   }
   for(let a=0;a<4;a++)f.push(quant(v.slice(Math.floor(v.length*a/4),Math.floor(v.length*(a+1)/4)),.5));
 }
 return f;
}
function vote6(f,trees){
 const s=[0,0,0];for(let a of trees){let i=0;while(a[i].length===4){const [k,t,l,r]=a[i];i=f[k]<=t?l:r}a[i].forEach((v,k)=>s[k]+=v)}
 const scores=s.map(x=>x/trees.length);return {scores,label:s.indexOf(Math.max(...s))};
}
if(typeof module!=='undefined')module.exports={shapeFeatures,vote6};
