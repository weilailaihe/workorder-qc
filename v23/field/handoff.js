/* Local review handoff. The counterfactual reopens every previously documented job on a changed part. */
'use strict';
const Handoff=(()=>{
 const chain=typeof module==='undefined'?Chain:require('./chain');
 function choose(list,items,active,k){
   const x=list.find(r=>r.id===items[active]?.id&&r.k===k)||list.find(r=>r.id===items[active]?.id)||list[0];
   return x?[items.findIndex(p=>p.id===x.id),x.k]:[-1,0]
 }
 function impact(s,diff){
   const rows=[];
   for(const item of diff){
     const tasks=s.tasks.get(item.id);
     if(!tasks)continue;
     if(item.type==='移出待确认')rows.push([item.lot,item.part,'主管',tasks[3].owner,tasks[3].ref,'移出待确认','保留主管待办和期限 '+tasks[3].due]);
     for(const [k,job]of tasks.entries()){
       if(job.status!=='已补证')continue;
       rows.push([item.lot,item.part,chain.roles[k],job.owner,job.ref,item.jobs.includes(k)?'重开':'保留',item.changes.map(x=>x.name).join('、')])
     }
   }
   const redo=rows.filter(x=>x[5]==='重开').length;
   return {rows,redo,retained:rows.filter(x=>x[5]==='保留').length}
 }
 function csv(view){
  return [['批次','件号','岗位','原责任人','原凭证','更正后','变更依据'],...view.rows].map(r=>r.map(v=>'"'+String(v).replace(/^\s*[+=@-]/,"'$&").replace(/"/g,'""')+'"').join(',')).join('\r\n')
 }
 function assertTarget(shown,p,k,id){
   if(!p||id!==p.id||!shown.some(x=>x.id===p.id&&x.k===k))throw Error('筛选结果或岗位已变化，请重新选中当前任务');
 }
 async function digest(raw){
   const data=await globalThis.crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw));
   return Array.from(new Uint8Array(data),a=>a.toString(16).padStart(2,'0')).join('')
 }
 async function wrap(s){
    const raw=chain.packet(s);
    const digestText=await digest(raw);
    const out='{"schema":"QC23-compact","checksum":"'+digestText+'","body":'+raw+'}';
    if(new TextEncoder().encode(out).length>96000000)throw Error('文件超出 96 MB，请分段归档');
    return out
 }
 async function read(file){
   if(file.version===23)return chain.restore(file);
   if(file.schema!=='QC23-compact'||file.checksum!==await digest(JSON.stringify(file.body)))throw Error('交接包校验不通过，未替换当前内容');
   return chain.restore(file.body)
 }
 return {choose,impact,csv,assertTarget,wrap,read}
})();
if(typeof module!=='undefined')module.exports=Handoff;