/* Deterministic review and local image ranking. No network. */
(function(root){
'use strict';
const units=x=>{
 const s=String(x).trim();if(!/^\d{1,6}(\.\d{1,6})?$/.test(s))throw Error('请输入非负毫米数，整数和小数各最多六位');
 const [a,b='']=s.split('.');return Number(a)*1000000+Number(b.padEnd(6,'0'));
};
const fmt=n=>(n/1000000).toFixed(6).replace(/0{1,4}$/,'').replace(/(\.\d)$/,'$10');
function check(n,t,x){
 const a=units(n),b=units(t),v=units(x);if(a<=b||b===0)throw Error('公差必须大于零且小于公称值');
 const l=a-b,h=a+b,z=Math.max(0,v-h,l-v);
 return {lo:fmt(l),hi:fmt(h),value:fmt(v),delta:fmt(z),kind:z?(v>h?'超上限':'低于下限'):v===l||v===h?'边界复测':'区间内',out:!!z,border:v===l||v===h,ratio:(v-a)/b};
}
function batch(rows){
 if(rows.length<2||rows.length>1001)throw Error('支持 1 至 1000 条记录');
 const header=rows[0].map(x=>String(x).trim()).join(',');
 if(header!=='测点,公称,公差,实测')throw Error('首行应为 测点,公称,公差,实测，单位均为 mm');
 let ids=new Set();
 return rows.slice(1).map((r,i)=>{
 let [name,n,t,x]=r;name=String(name||'').trim();
 if(r.length!==4||!name||ids.has(name)||name.length>48)throw Error('第 '+(i+2)+' 行列数或测点不合法，测点不可重复');
 ids.add(name);return {name,...check(n,t,x)};
 });
}
function scan(g,edge){
 if(g.length!==275000)throw Error('画幅不匹配');
 let f=[],hist=new Uint32Array(256);
 for(let y=0;y<250;y+=25)for(let x=0;x<1100;x+=50){
 let s=0,s2=0,b=0;
 for(let j=y;j<y+25;j++)for(let i=x;i<x+50;i++){let a=g[j*1100+i];if(i>=400)hist[a]++;s+=a;s2+=a*a;b+=a>150}
 f.push(s/1250,Math.sqrt(Math.max(0,s2/1250-(s/1250)**2)),255*b/1250);
 }
 let drift=Math.sqrt(f.reduce((s,v,i)=>s+((v-edge.mean[i])/edge.scale[i])**2,0)/660);
 let score=edge.trees.reduce((s,tree)=>{let q=tree[0];while(q[0]>=0)q=tree[Math.fround(f[q[0]])<=q[1]?q[2]:q[3]];return s+q[4]},0)/edge.trees.length;
 let k=255,sum=0;while(k>0&&(sum+=hist[k])<176)k--;
 let best=-1,bx=0,by=0;
 for(let y=105;y<140;y++)for(let x=775;x<1030;x++){
 let v=0;
 for(let j=y-1;j<=y+1;j++)for(let i=x-11;i<=x+11;i++){
 let p=j*1100+i;v+=Math.max(0,g[p]-Math.max(g[p-6600],g[p+6600]));
 }
 if(v>best){best=v;bx=x;by=y}
 }
 const light=best/(69*Math.max(30,k)),signal=light>=.063995;
 return {score,drift,light,signal,x:bx,y:by,warn:drift>edge.limit||k<50,disagree:signal!==(score>=edge.threshold)};
}
function reference(q,docs){
 const words=s=>new Set((String(s).replace(/\s/g,'').match(/(?=(..))/gu)||[]).length?Array.from(s.matchAll(/(?=(..))/gu),m=>m[1]):[]);
 const a=words(q);return docs.map((s,i)=>[i,s,[...words(s)].filter(w=>a.has(w)).length]).filter(r=>r[2]>0).sort((a,b)=>b[2]-a[2]).slice(0,3);
}
function review(a,signal){
 if(signal)return '转人工核验图像';
 if(a.some(e=>e.out))return '隔离待复测';
 if(a.some(e=>e.border))return '边界待复测';
 return '待人工确认';
}
function roi(vol,min,cost,adopt,fee,setup){
 const args=[vol,min,cost,adopt,fee,setup];if(args.some(a=>!Number.isFinite(a)||a<0)||adopt>100)throw Error('参数不合法');
 const hours=vol*min*adopt/6000,net=hours*cost-fee;
 return {hours,net,months:net>0?setup/net:null};
}
root.QC={check,batch,scan,reference,review,roi,fmt};
})(globalThis);

