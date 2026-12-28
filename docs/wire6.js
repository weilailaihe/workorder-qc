'use strict';
// Position-normalized features computed identically in Node and on a raw canvas.
function wireFeatures(p,w,h) {
  if(h<=w*1.6||h>22*w||p.length!==4*w*h||w<36||h<150)throw Error('需要竖向线端近照，裸铜向上、护套在下。');
  const f=[],profile=[],usage=[],stray=[];
  for(let j=0;j<48;j++){
    let count=0,red=0,ink=0,first=w,last=-1,center=0;
    const sums=new Array(8).fill(0);
    for(let x=0;x<w;x++){
      let copper=0;
      for(let k=0;k<6;k++){
        const y=Math.floor((j+(k+.5)/6)*h/48),i=(y*w+x)*4;
        const a=p[i],b=p[i+1],c=p[i+2],diff=a-c;
        if(a>1.5*b&&a>1.25*c&&a>120)red++;
        if(diff>=23&&a-b>=10&&a>68){copper++;sums[Math.floor(x*8/w)]++}
        ink+=Math.max(0,195-b);
      }
      if(copper>=2){first=Math.min(first,x);last=x;count++;center+=x}
    }
    let length=Math.max(0,last-first+1);
    profile.push(count/w);stray.push((length-count)/w);usage.push(red/(6*w));
    f.push(count/w,length/w,(length-count)/w,count?center/count/w:.5,red/(6*w),ink/(6*w*195),...sums.map(x=>x*8/(6*w)));
  }
  const start=profile.findIndex(v=>v>.006),coat=usage.findIndex(v=>v>.12);
  const a=profile.slice(Math.max(0,start),coat>start?coat:28),peak=Math.max(.001,...a);
  f.push(start/48,coat/48,peak,a.findIndex(v=>v>peak*.52)/48,Math.max(...stray),a.filter(v=>v>0&&v<peak*.2).length/48);
  return f;
}
function predictWire(features,net) {
  const logits=net.b.map((a,i)=>net.w[i].reduce((v,c,j)=>v+c*features[j],a));
  const m=Math.max(...logits),z=logits.map(v=>Math.exp(v-m));
  return {label:logits.indexOf(m),scores:z.map(v=>v/z.reduce((x,y)=>x+y,0))};
}
if(typeof module!=='undefined')module.exports={wireFeatures,predictWire};
