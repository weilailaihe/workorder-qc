'use strict';
const Lab=(()=>{
 const Q=typeof module==='undefined'?QC21:require('./engine'),F=typeof module==='undefined'?Flow:require('./flow'),S=typeof module==='undefined'?applyScope:require('./scope'),L=typeof module==='undefined'?Language23:require('./language');
 function input(seed){
   const id='QX-'+(500+seed),part='F-'+(101+7*seed),lot='N'+(32+seed),station=['研磨','外圆','铣削','冲压'][seed%4];
   const anchor={part,lot,rev:'B'+(seed%5+1),station},version=300+seed,other='F-'+(101+7*seed)+'0';
   const lead='客户书面无条件批准全批让步。',clauses=['但本次许可不含'+part+'。','本次授权已暂停执行。','适用清单缺页，范围无法核实。','仅排除'+other+'。','本函已过期。','未排除本件。','本次授权是否已撤销仍待核查。','本件不属于许可对象。'];
   const stamp={...anchor,role:'客户',source:'函-'+version,seq:version,form:'原件',text:lead+clauses[seed%clauses.length]};
   const notes=[{...stamp,part:other,source:'件-'+seed,seq:version+2,text:lead},stamp,{...stamp,seq:version-5,source:'旧-'+seed,text:lead},{...stamp,rev:'R0',seq:version+3,source:'版-'+seed,text:lead}];
   const offset=seed%4,rows=[0,1,2,3].map(i=>({...anchor,point:'轴径'+(i+1),source:'I'+seed+'-'+i,gauge:'J'+i,unit:'mm',time:5+i,min:'6.002',max:'6.022',value:'6.012',copy:'6.012',report:'6.012',event:'6.012',cal:true,independent:true}));
   const doc={id,lot,part,station,rev:anchor.rev,kind:3,product:'轴销',notes:notes.slice(offset).concat(notes.slice(0,offset)),rows};
   const revision=structuredClone(doc);revision.rows[offset].event=seed%2?'6.023':'6.001';
   return {doc,revision,one:'来函-'+seed,two:'更正-'+seed}
 }
 function baseline(o){
   const match=o.notes.filter(n=>['lot','part','station','rev'].every(k=>o[k]===n[k])).sort((a,b)=>b.seq-a.seq);
   const row=o.rows.find(x=>{const u=a=>Number(a.replace('.',''));return u(x.event)<=u(x.min)||u(x.event)>=u(x.max)});
   return {source:match[0].source,text:match[0].text,read:row?.source||'',hint:null,reopen:row?['检验','工艺','主管']:[]}
 }
 function tool(o,weights,lex,initial){
   const chain=typeof module==='undefined'?Chain:require('./chain');
   const record=doc=>({doc,stock:[],sign:[],ship:[],repair:[],return:[],alarms:[{id:'K',gauge:doc.rows[0].gauge,from:0,to:100}]});
   const delta=initial?chain.compare(chain.analyze(record(initial)),chain.analyze(record(o))):[];
   const reopen=delta.flatMap(p=>p.jobs.map(i=>chain.roles[i]));
   const r=L.local(S(o,Q.annotate(Q.inspect(o),weights),Q),lex);
   const row=r.lines.find(x=>x.limit);
   return {source:r.selected.source,text:r.selected.text,read:row?o.rows[row.i-1].source:'',hint:r.code[2],why:r.localReason,reopen}
 }
 function truth(seed){
   return {source:'函-'+(300+seed),state:['缺','缺','查','齐','缺','齐','查','缺'][seed%8],read:'I'+seed+'-'+seed%4}
 }
 function outcome(seed,answer){
   const target=truth(seed);
   return ['source','state','read'].filter(k=>answer[k]!==target[k]).concat(answer.roles==='检验、工艺、主管'?[]:['roles'],answer.owner===('Q'+(seed+3))?[]:['owner'])
 }
 function economics(n,w,b,other,fixed,model,share){
   const rate=n*w/3600,full=fixed+model*n,net=rate*(b*share-(1-share)*other)-full;
   return {net,minimum:rate>0&&b+other>0?(full/rate+other)/(b+other):null,limit:share>0&&rate>0?(full/rate+other*(1-share))/share:null}
 }
 return {input,tool,baseline,truth,outcome,economics}
})();
if(typeof module!=='undefined')module.exports=Lab;
