/* v23 • serialised parts. A route is not permission to release goods. */
'use strict';
const Chain=(()=>{
const Q=typeof module==='undefined'?QC21:require('./engine.js'),sc=typeof module==='undefined'?applyScope:require('./scope.js');
const volume=typeof module==='undefined'?volumeExample:require('./scale.js');
const roles=['检验','仓库','工艺','主管'],locations=['在库','在途','客户处','返工','去向不明'];
const kinds=['stock','ship','return','repair','sign'],labels={stock:'库存',ship:'发运',return:'退货',repair:'返工',sign:'签批'};
const text=x=>typeof x==='string'?x.trim():'',key=r=>JSON.stringify([text(r.lot),text(r.part)]),ok=r=>text(r.lot)&&text(r.part);
const clone=structuredClone;
function fixture(base,n=10000){
 let doc=volume(base);doc.rows=Array.from({length:n},(_,i)=>{
   let r=doc.rows[i%10000],bin=Math.floor(i/10000);
   return {...r,time:i+1,lot:bin?'B'+bin+r.lot:r.lot,station:['车削','磨削','返修'][i%3],source:'EV'+(100000+i)}
 });delete doc.alert;
 const alarms=[{gauge:'G6',from:1,to:504,id:'CAL06'}];
 const data={doc,alarms,...Object.fromEntries(kinds.map(k=>[k,[]]))};
 let j=0;
 const seen=new Set();
 for(let r of doc.rows){
   if(seen.has(key(r))||r.gauge!=='G6'||r.time>504)continue;seen.add(key(r));
   const add=(k,seq,state)=>data[k].push({lot:r.lot,part:r.part,seq,state,qty:1,id:k+'-'+j+'-'+seq});
   add('stock',1,'在库');add('sign',1,'旧版失效');add('sign',2,'已登记');
   if(j>=18)add('ship',2,'在途');
   if(j>=25)add('ship',3,'客户处');
   if(j>=34){add('return',4,'在途');if(j<39)add('repair',5,'返工');else add('stock',5,'去向不明')}
   j++
 }
 return data
}
function analyze(d){
 const {doc,alarms}=d;
 if(!doc||!Array.isArray(doc.notes)||!Array.isArray(doc.rows))throw Error('缺少测量字段');
 if(!Array.isArray(alarms)||alarms.length>64||doc.alert)throw Error('以 alarms 数组指明校准区间，不能重复使用 alert');
 const windows=alarms.map(a=>{
   if(!text(a.id)||!text(a.gauge)||!Number.isSafeInteger(a.from)||!Number.isSafeInteger(a.to)||a.from>a.to)throw Error('校准记录主键、量具或区间无效');
   return a
 });
 const facts=sc(doc,Q.inspect(doc),Q),rows=new Map(),parts=new Map(),exception=[],excluded=[],raw=[],hits=[],doubts=[];
 const ids=new Map();
 for(let k of kinds){
   if(!Array.isArray(d[k])||d[k].length>100000)throw Error('缺表或超限 '+k);
   d[k].forEach((e,i)=>{
     if(!ok(e)||!text(e.state)||!text(e.id)||!Number.isSafeInteger(e.seq)||e.seq<0)throw Error(labels[k]+'第'+(i+1)+'行缺少批件、序号或索引');
     const id=key(e);if(!rows.has(id))rows.set(id,[]);
     rows.get(id).push({...e,table:k});ids.set(text(e.id),(ids.get(text(e.id))||0)+1)
   })
 }
 if(new Set(windows.map(a=>text(a.id))).size!==windows.length)throw Error('校准记录编号重复');
 for(let line of facts.lines){
   const r=doc.rows[line.i-1],id=key(r),g=text(r.gauge),time=Number.isSafeInteger(r.time),test=a=>(!g||g===text(a.gauge))&&(!time||a.from<=r.time&&r.time<=a.to);
   let cand=windows.filter(test),maybe=cand.length>0&&(!g||!time||!ok(r)||!text(r.station)),hit=cand.length&&!maybe;
   const why=[];
   if(hit){why.push('量具命中 '+cand.map(a=>a.id).join(' / '));hits.push(line.i)}
   if(maybe){why.push('量具、工位、时间或批件待查');doubts.push(line.i)}
   if(line.limit||line.repeatBad)why.push('触限、越限或复测待核');
   if(line.error)why.push(line.unitMissing?'单位缺失或无法识别，待核原件':'校准、来源或读数异常');
   if(!ok(r)){exception.push(line.i);continue}
   const event={i:line.i,id,why:why.join('，')||'未落入校准区间，未发现读数异常',hit:!!hit,maybe,unitMissing:line.unitMissing,cal:cand};
   if(!parts.has(id))parts.set(id,{id,lot:text(r.lot),part:text(r.part),events:[],focus:[]});
   const p=parts.get(id);p.events.push(event);
   if(why.length)p.focus.push(event);
   raw.push(event)
 }
 const unitRows=facts.lines.filter(l=>l.unitMissing).map(l=>l.i),unresolved=[...new Set([...doubts,...unitRows])];
 const items=[],counts=Object.fromEntries(locations.map(x=>[x,0]));
 for(let p of parts.values()){
   if(!p.focus.length){excluded.push(p);continue}
   p.scope=p.focus.some(a=>a.maybe||a.unitMissing)?'不能排除':'确认追查';
   p.history=(rows.get(p.id)||[]).sort((a,b)=>a.seq-b.seq);
   const latest=xs=>xs.filter(x=>x.seq===xs.at(-1)?.seq);
   let legs=p.history.filter(x=>x.table!=='sign'),now=latest(legs),sig=latest(p.history.filter(x=>x.table==='sign'));
   p.anomaly=now.length!==1?'流向缺失或同序冲突':legs.some(x=>x.qty!==1||ids.get(text(x.id))!==1)?'数量或编号冲突':!locations.includes(now[0].state)||now[0].state==='去向不明'?'尚无可核去向':'';
   p.place=p.anomaly?'去向不明':now[0].state;
   p.sign=sig.length===1&&ids.get(text(sig[0].id))===1&&sig[0].qty===1&&sig[0].state==='已登记'?'已登记':'签批待核';
   p.blocked=!!(p.anomaly||p.scope==='不能排除'||p.sign!=='已登记'||exception.length);
   counts[p.place]++;items.push(p)
 }
 const orphan=[...rows.keys()].filter(id=>!parts.has(id));
 return {doc,items,excluded,exception,counts,hits,doubts,unitRows,unresolved,orphan,approved:false}
}
function compare(a,b){
 const old=new Map(a.items.map(p=>[p.id,p])),next=new Map(b.items.map(p=>[p.id,p]));
 const delta=[];
 for(let id of new Set([...old.keys(),...next.keys()])){
   const x=old.get(id),y=next.get(id),changes=[],jobs=new Set();
   const diff=(name,old,value,affected)=>{
     if(JSON.stringify(old)===JSON.stringify(value))return;
     changes.push({name,old:old??null,value:value??null});affected.concat(3).forEach(k=>jobs.add(k))
   };
   if(!x||!y)diff('范围',x?.scope,y?.scope,[0,1,2]);
   else{
     for(let k of ['id','rev','station','product'])diff('工单.'+k,a.doc[k],b.doc[k],[0,1,2]);
     diff('跟踪状态',x.scope,y.scope,[0,1,2]);
     diff('移出原因',x.held?x.anomaly:null,y.held?y.anomaly:null,[0,1,2]);
     diff('原件',a.doc.notes.filter(n=>key(n)===id),b.doc.notes.filter(n=>key(n)===id),[2]);
     const project=(u,p)=>p.events.map(e=>({...u.doc.rows[e.i-1],calibration:e.cal.map(({id,gauge,version})=>[id,gauge,version]).sort(),reason:e.why})).sort((i,j)=>String(i.source).localeCompare(String(j.source)));
     const before=project(a,x),after=project(b,y);
     for(let i=0;i<Math.max(before.length,after.length);i++){
       let c=before[i]||{},d=after[i]||{};
       for(let k of new Set([...Object.keys(c),...Object.keys(d)]))diff((c.source||d.source)+'.'+k,c[k],d[k],['station','calibration','source','gauge','time'].includes(k)?[0,1,2]:[0,2])
     }
     for(let k of kinds)diff(labels[k],x.history.filter(e=>e.table===k),y.history.filter(e=>e.table===k),k==='sign'?[]:k==='repair'?[0,1,2]:[1]);
     diff('签批有效性',x.sign,y.sign,[]);diff('流向判断',x.place,y.place,[1]);diff('核查限制',x.blocked,y.blocked,[]);
   }
   if(changes.length)delta.push({id,part:(x||y).part,lot:(x||y).lot,type:!x?'新增':!y?'移出待确认':x.scope!==y.scope?y.scope:'变更',changes,jobs:[...jobs].sort()})
 }
 return delta
}
function initial(data){
 const a=analyze(data);
 return {data,a,series:[],used:new Set(),tasks:new Map(a.items.map(p=>[p.id,blank()])),log:[],last:[],approved:false}
}
function blank(){return roles.map(()=>({owner:'',due:'',ref:'',status:'待处理'}))}
function assign(s,ids,k,owner,due){
 if(!roles[k]||!Number.isInteger(k)||!ids.length||!text(owner)||owner.length>32||!/^\d{4}-\d\d-\d\d$/.test(due)||!Number.isFinite(Date.parse(due))||new Date(due).toISOString().slice(0,10)!==due||ids.some(id=>!s.tasks.has(id)||s.tasks.get(id)[k].status==='已补证'))throw Error('请核对岗位、代号、未完成任务和有效日期');
 for(let id of ids)Object.assign(s.tasks.get(id)[k],{owner,due});
 s.log.push({op:'assign',ids:ids.slice(),k,owner,due})
}
function mark(s,id,k,ref,mode='已补证'){
 const t=s.tasks.get(id),p=s.a.items.find(p=>p.id===id);
 ref=text(ref);
 if(!p||!Number.isInteger(k)||!t[k]?.owner||ref.length<2||ref.length>120||!['已补证','已退回'].includes(mode))throw Error('先分派，填写凭证编号或退回原因');
 if(p.held&&mode==='已补证')throw Error('移出待确认，不得用普通补证消除，请补回测量行或由主管核对移出依据');
 if(mode==='已补证'){
   if(t[k].status===mode||s.used.has(ref))throw Error('任务已补证或引用重复');
   if(k===3&&(p.blocked||t.slice(0,3).some(a=>a.status!=='已补证')))throw Error('先消除追溯疑点、核齐上游与签批');
   s.used.add(ref)
 }
 Object.assign(t[k],{ref,status:mode});
 if(k!==3&&t[3].status==='已补证')Object.assign(t[3],{status:'重开',ref:''});
 s.log.push({op:'mark',id,k,ref,mode})
}

// A revision is a new observation, never implicit evidence of disposition.
function retain(a,b){
 const live=new Set(b.items.map(x=>x.id)),outside=new Map(b.excluded.map(x=>[x.id,x]));
 const held=new Set();
 for(const x of a.items){
   if(live.has(x.id))continue;
   const y=outside.get(x.id),why=y?'不再命中追查条件，需复核移出依据':'本版测量记录缺失，需补回原件或登记移出依据';
   b.items.push({id:x.id,part:x.part,lot:x.lot,scope:'移出待确认',held:true,blocked:true,place:'去向不明',
     anomaly:why,events:[],focus:[],history:[],sign:'未确认',priorPlace:x.priorPlace||x.place});
   held.add(x.id);b.counts['去向不明']++;
 }
 if(held.size)b.excluded=b.excluded.filter(x=>!held.has(x.id));
 return b
}
function retire(s,id,owner,ref){
 const p=s.a.items.find(x=>x.id===id),who=s.tasks.get(id)?.[3];
 ref=text(ref);owner=text(owner);
 if(!p?.held||!owner||owner!==who?.owner||!who.due||ref.length<4||ref.length>120||s.used.has(ref))throw Error('仅限已分派主管登记移出，请核对代号、期限和独立依据编号');
 const counts={...s.a.counts};counts[p.place]--;
 const next={...s,a:{...s.a,items:s.a.items.filter(x=>x.id!==id),counts},tasks:new Map(s.tasks),
   used:new Set(s.used),log:[...s.log,{op:'retire',id,owner,ref,due:who.due}]};
 next.tasks.delete(id);next.used.add(ref);
 packet(next);Object.assign(s,next)
}
function exits(s){
 return [...s.series.flatMap(x=>x.log),...s.log].filter(x=>x.op==='retire')
}

function revise(s,data,restoring=false){
 if(s.series.length>=50)throw Error('已到 50 次变更上限。请保存交接包，另存当前七表作为新工单重新核对。');
 if(!restoring&&data.doc.rows.length===s.data.doc.rows.length)data=expandFrame(s.data,compactFrame(s.data,data));
 const b=retain(s.a,analyze(data)),diff=compare(s.a,b),tasks=new Map();
 for(let p of b.items)tasks.set(p.id,clone(s.tasks.get(p.id)||blank()));
 let reopened=0;
 for(let z of diff)if(tasks.has(z.id))for(let k of z.jobs){
   const t=tasks.get(z.id)[k];if(t.status==='已补证'){t.status='重开';t.ref='';reopened++}
 }
 if(s.data.doc.id!==data.doc.id)throw Error('不能跨工单合并，请单独导入');
 const step={data:s.data,log:s.log,diff,reopened,intervals:JSON.stringify(s.data.alarms)!==JSON.stringify(data.alarms)?[s.data.alarms,data.alarms]:null};
 if(!restoring)packet({...s,series:[...s.series,step],data,log:[],tasks});
 const compareView=typeof module==='undefined'?Handoff:require('./handoff.js');
 s.lastView=compareView.impact(s,diff);
 s.series.push(step);s.log=[];s.last=diff;s.a=b;s.tasks=tasks;s.data=data;return reopened
}
function legacyPacket(s){return JSON.stringify({version:23,series:s.series,data:s.data,log:s.log,summary:[...s.tasks],approved:false})}

// The first snapshot is complete. Later snapshots share unchanged measurement rows.
// Other tables and the replayable history remain in each frame. Reject, never trim.
const cap=95999800,maxVersions=50,enc=new TextEncoder();
function compactFrame(before,data){
 if(!before)return data;
 const a=before.doc.rows,b=data.doc.rows,edits=[];
 for(let i=0;i<b.length;i++){
   if(a[i]===b[i]||JSON.stringify(a[i])===JSON.stringify(b[i]))continue;
   edits.push([i,b[i]])
 }
 return {...data,doc:{...data.doc,rows:{length:b.length,edits}}}
}
function expandFrame(before,data){
 if(!before)return data;
 const {length,edits}=data.doc.rows;
 if(!Number.isSafeInteger(length)||length<1||length>50000||!Array.isArray(edits)||edits.length>length)throw Error('差异行数无效');
 const rows=before.doc.rows.slice(0,length);
 let prior=-1;
 for(const [i,item]of edits){
    if(!Number.isInteger(i)||i<=prior||i>=length||!item||typeof item!=='object')throw Error('差异行号或内容无效');
    rows[i]=item;prior=i
 }
 if(rows.length!==length||Object.keys(rows).length!==length)throw Error('缺少变更原行');
 return {...data,doc:{...data.doc,rows}}
}
function packet(s){
 if(s.series.length>maxVersions)throw Error('超出 50 次变更上限，请先归档');
 let last;
 const step=x=>{const data=compactFrame(last,x.data);last=x.data;return data};
 const series=s.series.map(x=>({...x,data:step(x)}));
 const raw=JSON.stringify({version:2301,series,data:step(s),log:s.log,summary:[...s.tasks],approved:false});
 if(enc.encode(raw).length>cap)throw Error('交接包将超过 96 MB。请保存当前历史，再以新版七表另起工单。');
 return raw
}
function restore(file){
 const legacy=file.version===23;
 if((!legacy&&file.version!==2301)||!Array.isArray(file.series)||file.series.length>maxVersions||file.approved!==false)throw Error('版本或权限错误');
 const raw=JSON.stringify(file);
 if(enc.encode(raw).length>cap)throw Error('交接包超出 96 MB');
 let s;
 for(const step of [...file.series,file]){
   const data=legacy?step.data:expandFrame(s?.data,step.data);
   if(!s)s=initial(data);else revise(s,data,true);
   for(let x of step.log){
     if(x.op==='retire')retire(s,x.id,x.owner,x.ref);
     else if(x.op==='mark')mark(s,x.id,x.k,x.ref,x.mode);
     else if(x.op==='assign')assign(s,x.ids,x.k,x.owner,x.due);else throw Error('未知操作')
   }
 }
 if((legacy?legacyPacket(s):packet(s))!==raw)throw Error('变更链与摘要不符，或历史缺失单位，请按原件复核');
 if(legacy)packet(s);
 return s
}
// Validate edits before replacing the active task ledger.
function change(s,fn){
 const tmp={...s,tasks:clone(s.tasks),log:s.log.slice(),used:new Set(s.used)};
 fn(tmp);packet(tmp);Object.assign(s,{tasks:tmp.tasks,log:tmp.log,used:tmp.used})
}
function tasks(s,today=new Date().toLocaleDateString('sv-SE')){
 return s.a.items.flatMap(p=>s.tasks.get(p.id).map((a,k)=>({...a,k,id:p.id,part:p.part,lot:p.lot,role:roles[k],place:p.place,scope:p.scope,alert:p.anomaly||p.sign,lines:p.focus.map(e=>e.i).join('/'),late:!!a.due&&a.due<today&&a.status!=='已补证'})))
}
function csv(s){
 const keys='lot part role owner due ref status late place scope lines alert'.split(' ');
 return [['批次','件号','岗位','责任人','期限','凭证或退回原因','状态','逾期','去向','范围','原行','流向或签批'],...tasks(s).map(t=>keys.map(k=>t[k]))].map(row=>row.map(x=>'"'+String(x).replace(/^\s*[=+@-]/,"'$&").replace(/"/g,'""')+'"').join(',')).join('\r\n')
}
function report(s){
 let t=tasks(s),a=s.a;
 return ['8D 协作草稿 · '+a.doc.id+' · 第 '+(s.series.length+1)+' 版','D1 责任分工见任务表，已分派 '+t.filter(a=>a.owner).length+'/'+t.length,'D2 问题界定：'+a.hits.length+' 行关联，另有 '+a.unresolved.length+' 行不能排除（含单位待核 '+a.unitRows.length+' 行），'+a.exception.length+' 行无批件，'+a.orphan.length+' 组孤立凭证','移出待确认 '+a.items.filter(p=>p.held).length+' 件。'+a.items.filter(p=>p.held).map(p=>p.lot+'/'+p.part+' · '+(s.tasks.get(p.id)[3].owner||'未派')+' '+s.tasks.get(p.id)[3].due).join('，')+' 已记录移出 '+exits(s).map(x=>x.id+' '+x.owner+' '+x.ref).join('，'),'D3 遏制：'+Object.entries(a.counts).map(([l,n])=>l+' '+n).join('，')+'。追查 '+a.items.length+' 件，隔离执行需另核。','D4 追查量具和工位，根因待验证','D5 纠正措施待工艺确认','D6 已补证 '+t.filter(z=>z.status==='已补证').length+'/'+t.length+'，重开 '+t.filter(z=>z.status==='重开').length+'，逾期 '+t.filter(z=>z.late).length,'D7 本次范围变化 '+s.last.length+' 件，移出仍需人工确认','D8 仅记录，不放行、不结案。'].join('\n\n')
}
function demo(base){
 let s=initial(fixture(base));
 for(let k=0;k<4;k++){
   assign(s,s.a.items.map(p=>p.id),k,['QC07','WH03','PE02','QA01'][k],'2027-01-08');
   for(let p of s.a.items)if(!p.blocked||k!==3)mark(s,p.id,k,'档案-'+k+'-'+p.part)
 }
 return s
}
return {retain,retire,exits,change,analyze,roles,locations,fixture,demo,initial,assign,mark,revise,compare,packet,restore,tasks,csv,report}
})();
if(typeof module!=='undefined')module.exports=Chain;
