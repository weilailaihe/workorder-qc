/* Inference for a compact, exported multinomial logistic model. */
'use strict';
const Language23=(()=>{
 const signals=typeof module==='undefined'?signals23:require('./signals.js');
 const Q=typeof module==='undefined'?QC21:require('./engine.js'),labels=['齐','缺','查'];
 function tokenize(s,k){
   const t='第'+k+'类'+s.normalize('NFKC').toLowerCase().replace(/\d+/g,'#').replace(/[^a-z0-9一-鿿#]/g,'');
   return t
 }
 function score(text,k,lex){
   let v=lex.base.slice(),z=0,t=tokenize(text,k),keys=new Set();
   for(let i=0;i<t.length;i++)for(let j=1;j<=4&&i+j<=t.length;j++){
     const gram=t.slice(i,i+j);
     if(!Object.hasOwn(lex.v,gram)||keys.has(gram))continue;
     keys.add(gram);let a=lex.v[gram];
     z+=a[0]*a[0]
   }
   const norm=Math.sqrt(z||1);
   for(let g of keys){let a=lex.v[g];for(let i=0;i<3;i++)v[i]+=a[0]*a[i+1]/norm}
   const p=v.map(x=>Math.exp(x-Math.max(...v))),total=p.reduce((a,b)=>a+b,0);
   let top=p.indexOf(Math.max(...p)),ratio=p[top]/total;
   return {pred:labels[top],score:ratio,support:keys.size,prob:p.map(x=>x/total)}
 }
 function facts(text,k){
    if(k!==2)return null;
    const normalized=text.normalize('NFKC').replace(/[零〇一二三四五六七八九十百千两]+(?=[件只根个台套枚片条])/g,x=>{
      let sum=0,d=0;
      for(let c of x.replaceAll('两','二').replaceAll('〇','零')){
        let u={十:10,百:100,千:1000}[c];
        if(u){sum+=(d||1)*u;d=0}else d=10*d+'零一二三四五六七八九'.indexOf(c)
      }
      return String(sum+d)
    });
    const ns=[...normalized.matchAll(/(\d{1,7})\s*[件只根个台套枚片条]/g)].map(m=>Number(m[1]));
    if(ns.length<2||/原先|先前|曾经|首检|前次|之前|另|补测|补检|重做|更正|初测|上批|邻|对照/.test(text))return null;
    if(ns.length===2&&ns[0]!==ns[1]&&/全批|整批|总数|正式件|本批|合计/.test(text)&&/合格|通过|测了|实测|完成/.test(text)&&!/(损|糊|不详|不明|模糊|未知|冲突|无法|不清)/.test(text))return '查';
    return null
 }
 function local(r,lex){
   const n=r.selected,deny=Q.clearance(r);
   r.approved=false;
   if(deny){r.code[2]=deny.state;r.localReason=deny.reason;return r}
   const val=score(n.text,n.kind,lex),bad=facts(n.text,n.kind);
   r.learning=val;let y=val.pred;
   if(val.support<6||val.score<(y==='齐'?lex.positive:lex.other))y='查';
   if(y==='齐'&&(bad||r.counter||n.negative&&val.score<.96))y='查';
   const a=signals(n);r.signals=a;
   if(a.doubt)y='查';
   else if(a.veto)y='缺';
   else if(a.missing&&val.pred!=='查'&&!bad&&(!a.positive||val.pred==='缺'||val.score<.87))y='缺';
   else if(a.missing&&y==='齐')y='查';
   else if(a.positive&&!bad&&!a.missing&&!r.counter&&val.prob[2]<.25&&val.prob[0]>=.31)y='齐';
   else if(!a.positive&&val.pred==='齐'&&val.score<.90)y='查';
   if(n.analysis?.support&&!bad&&!r.counter&&!a.doubt&&!a.veto&&!n.block&&!n.outside&&val.prob[2]<.5)y='齐';
   r.localReason=y!==val.pred?'存在反证线索、数量疑点或表达超出训练支持范围':'本地语义分类，仅作人工核查顺序建议';
   r.code[2]=y;
   r.jobs=r.jobs.filter(x=>x!=='调取'+Q.want[n.kind]);r.jobs.push(y==='齐'?'请授权人员核实原件后签认':'调取'+Q.want[n.kind]);return r
 }
 function online(r,claim,review){
   const n=r.selected;
   if(!n||!Array.isArray(claim)||claim.length!==3||claim[1]!==n.text||!labels.includes(claim[0]))return Q.arbitrate(r,null,null);
   const forced=Q.clearance(r);if(forced)return Q.arbitrate(r,claim,review);
   if(claim[0]==='齐'&&signals(n).veto)return {code:[...r.code.slice(0,2),'查'],valid:true,quote:n.text,task:Q.want[n.kind],reason:['原文含有与模型齐全意见不一致的否定证据，需人工复核'],approved:false};
   if(claim[0]==='齐'&&facts(n.text,n.kind))return {code:[...r.code.slice(0,2),'查'],valid:true,quote:n.text,task:Q.want[n.kind],reason:['数量关系存在疑点，请人工核对分母与原件'],approved:false};
   return Q.arbitrate(r,claim,review)
 }
 return {score,local,online,facts}
})();
if(typeof module!=='undefined')module.exports=Language23;
