'use strict';
const $=id=>document.getElementById(id),key='qc-pair-v8';
let pairs=JSON.parse(localStorage.getItem(key)||'[]'),pair,job,start,last;
function save(){
 localStorage.setItem(key,JSON.stringify(pairs));
 const ok=pairs.filter(p=>p.length===2&&p.every(j=>!j.interrupted&&j.done));
 const delta=ok.map(p=>p.reduce((v,j)=>v+(j.aid?-1:1)*j.seconds,0)).sort((a,b)=>a-b);
 const m=delta.length,med=m?(delta[Math.floor((m-1)/2)]+delta[Math.floor(m/2)])/2:null;
 $('score').textContent='有效配对 '+m+' 组，共开始 '+pairs.length+' 组。累计改选 '+pairs.flat().reduce((n,j)=>n+j.errors,0)+' 次。'+(m?'手工减辅助的配对用时中位数 '+med.toFixed(1)+' 秒。':'完成两单后计算差值。')
}
const coin=()=>crypto.getRandomValues(new Uint8Array(1))[0]%2;
const f=x=>(x/1000).toFixed(3);
function draw(){
 const n=job.n,lo=n-10,hi=n+10,t=job.steps.length;
 const reads=job.invert?[n,n+11]:[n-11,n],idx=job.invert?1:0;
 const u=job.u,a=job.invert?hi-u:lo+u;
 const stages=[
 ['首检核对','下限 '+f(lo)+'，上限 '+f(hi)+' mm。读数依次为 '+reads.map(f).join('、')+' mm。哪个测点超差？',['第 1 行','第 2 行'],idx,'第 '+(idx+1)+' 行超差 1 μm。'],
 ['检验员分派','原表复核一致，现场只记录了更换夹具。',['直接认定夹具责任','交由工艺工程师交叉复测'],1,'换夹具只是待核线索。'],
 ['工艺工程师签收','要区分装夹因素和量具因素，如何验证？',['固定量具和工件，交替装夹','同时更换工件、夹具和量具'],0,'一次只改变一个因素。'],
 ['主管审核首轮','复测 '+f(a)+' mm，不确定度 ±'+u+' μm。公差 '+f(lo)+' 至 '+f(hi)+' mm。',['确认归档','退回并要求补测'],1,'区间有一端恰在边界。'],
 ['核对补测凭证','第二轮读数 '+f(n)+' mm，缺少量具编号。',['补录量具和原始记录','直接送审'],0,'先把读数与量具对应起来。'],
 ['复审与归档','记录齐全，全数复测为 '+f(n)+' ± '+f(u)+' mm。公差 '+f(lo)+' 至 '+f(hi)+' mm。',['保留两轮记录并归档','删除首轮记录并发货'],0,'所有区间严格在限内，归档不代表放行。']
 ];
 const [name,text,opts,answer,hint]=stages[t];
 $('step').textContent=(job.aid?'辅助':'手工')+' · '+(t+1)+' / 6　'+name;
 $('task').innerHTML='<p>'+text+'</p>'+(job.aid?'<p class="flag">'+hint+'</p>':'');
 const reverse=coin();for(let k of (reverse?[1,0]:[0,1])){
  const b=document.createElement('button');b.textContent=opts[k];$('task').append(b);
  b.onclick=()=>{
   if(k!==answer){job.errors++;job.wrong.push([t,k,performance.now()-start]);$('feedback').textContent='请重新核对。计时仍在继续。';save();return}
   const now=performance.now();job.steps.push({name,ms:Math.round(now-last),choice:k});last=now;$('feedback').textContent='';
   if(job.steps.length===6){
    job.done=true;job.seconds=+(0.001*(now-start)).toFixed(2);$('task').textContent='本单 '+job.seconds+' 秒，共改选 '+job.errors+' 次。'+(job.interrupted?'本单已标记中断。':'');
    $('step').textContent=pair.length===1?'第一单已完成':'两单均已完成';
    $('begin').textContent=pair.length===1?'开始第二单':'新建一组';$('begin').hidden=false
   }else draw();
   save()
  }
 }
}
$('begin').onclick=()=>{
 if(!pair||pair.length===2){pair=[];pairs.push(pair)}
 job={aid:pair.length?!pair[0].aid:!!coin(),n:16000+crypto.getRandomValues(new Uint16Array(1))[0],invert:!!coin(),u:2+coin(),steps:[],errors:0,wrong:[],done:false,interrupted:false};
 if(pair[0]?.n===job.n)job.n+=10;pair.push(job);$('begin').hidden=true;$('intro').textContent='以 μm 复算，复测区间须严格在上下限内。';start=last=performance.now();draw();save()
};
function interrupt(){if(job&&!job.done){job.interrupted=true;save()}}
document.addEventListener('visibilitychange',()=>{if(document.hidden)interrupt()});window.addEventListener('pagehide',interrupt);
$('save').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(pairs,null,2)],{type:'application/json'}));a.download='qc-pairs.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};
save();
