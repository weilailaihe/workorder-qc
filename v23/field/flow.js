'use strict';
const Flow=(()=>{
 const cols='lot,part,point,min,max,value,copy,report,event,source,unit,independent,cal,gauge,time,eventUnit,repeat,repeatUnit,alertGauge,alertFrom,alertTo'.split(',');
 const trim=x=>typeof x==='string'?x.trim():'';
 const jobs=['检验 · 核原件与复测','仓库 · 核在库和在途','工艺 · 补整改验证','主管 · 复核缺口'];
 function cleanCell(x){
   x=String(x??'').trim();
   if(/[\r\n,"]/.test(x)||(/^[+=@\-\t]/.test(x)&&!/^[-+]?\d+(?:\.\d+)?$/.test(x)))throw Error('CSV 字段含公式或分隔符，请改用 JSON');
   return x
 }
 function csv(o){
   return [cols.join(','),...o.rows.map(r=>{
     const x={...r,alertGauge:o.alert?.gauge,alertFrom:o.alert?.from,alertTo:o.alert?.to};
     return cols.map(k=>cleanCell(x[k])).join(',')
   })].join('\r\n')
 }
 function parseCSV(data){
  const lines=data.trim().split(/\r?\n/),header=lines.shift();
  if(!lines.length||lines.length>50000||header!==cols.join(',')&&header!==cols.slice(0,15).join(','))throw Error('请使用下载的 CSV 表头并保留 1 至 50000 行记录');
  const fields=header.split(',');
  let alarm;
  const rows=lines.map((line,i)=>{
   const parts=line.split(',');if(parts.length!==fields.length)throw Error('第 '+(i+1)+' 行列数不符');
   const row=Object.fromEntries(fields.map((k,j)=>[k,cleanCell(parts[j])]));
   for(const optional of ['eventUnit','repeatUnit'])if(row[optional]==='')delete row[optional];
   for(const key of ['cal','independent']){
    if(!/^(true|false)$/i.test(row[key]))throw Error('校准和独立来源需用 true 或 false 声明');
    row[key]=row[key].toLowerCase()==='true'
   }
   function integer(x){if(!x)return null;if(!/^-?\d+$/.test(x)||!Number.isSafeInteger(+x))throw Error('时间序必须是安全整数');return +x}
   row.time=integer(row.time);
   const alert=(row.alertGauge||row.alertFrom||row.alertTo)?{gauge:row.alertGauge,from:integer(row.alertFrom),to:integer(row.alertTo)}:null;
   if(i&&JSON.stringify(alert)!==JSON.stringify(alarm))throw Error('请在各行填写一致的量具追溯范围');
   alarm=alert;delete row.alertGauge;delete row.alertFrom;delete row.alertTo;
   return row
  });
  const mixed=new Set(rows.map(x=>JSON.stringify([x.lot,x.part]))).size>1;
  return {id:'CSV-'+rows.length,product:mixed?'多件测量表':'单件测量表',kind:2,lot:mixed?'多批件':rows[0].lot||'待核',part:mixed?'逐件回查':rows[0].part||'待核',station:'待核',rev:'待核',rows,notes:[],alert:alarm,measurementOnly:true}
 }
 function prepare(o){
   if(!o||!Array.isArray(o.rows)||!Array.isArray(o.notes))throw Error('请检查工单结构');
   if(o.measurementOnly||!o.rows.some(x=>trim(x.lot)===trim(o.lot)&&trim(x.part)&&trim(x.part)===trim(o.part))){
     if(o.notes.length)throw Error('凭证未与测量行的批号和件号绑定。请核对或清空凭证。')
   }
   return o
 }
 function snapshot(o){
   // Bind the entire submitted data including original text, calibration, units,
   // station and version. This catches accidental reuse and is not a signature.
   return JSON.stringify(o,(key,value)=>value&&typeof value==='object'&&!Array.isArray(value)
      ?Object.fromEntries(Object.keys(value).sort().map(k=>[k,value[k]])):value)
 }
 function create(o,r){
   const map=new Map(),unknown=[];
   for(const x of r.lines){
      const i=x.i,row=o.rows[i-1],lot=trim(row.lot),part=trim(row.part);
      if(x.unitMissing&&!x.unresolved&&lot&&part)unknown.push(i);
      if(x.unresolved||!lot||!part){unknown.push(i);continue}
      if(!(x.linked||x.limit||x.error||x.repeatBad))continue;
      const key=JSON.stringify([lot,part]);
      if(!map.has(key))map.set(key,{lot,part,lines:[],events:[],states:jobs.map(()=> '待核')});
      const item=map.get(key);item.lines.push(i);item.events.push(row.source||'待查')
   }
   const book={id:o.id,input:snapshot(o),items:[...map.values()],unknown,log:[],approved:false};
   if(!o.measurementOnly&&r.code[2]!=='齐'&&Number.isInteger(o.kind))attach(book,o,r,false);
   return book
 }
 function attach(book,o,r,model){
   const lot=trim(o.lot),part=trim(o.part),n=r.selected;
   let entry=book.items.find(t=>t.lot===lot&&t.part===part);
   if(entry?.certificate)return;
   if(!entry){
     entry={lot,part,lines:[],events:[],states:['不涉及','不涉及','不涉及','待核']};
     entry.states[[1,2,0,2][o.kind]]='待核';book.items.push(entry)
   }
   const state=model?'查':r.code[2];
   entry.certificate={kind:r.kind,source:n?.source||'未定位',state,reason:model?'模型曾报告分歧，请重新核对原件':r.localReason||n?.reason||'需核对凭证',rev:o.rev};
   entry.events.push('凭证 '+entry.certificate.source+' · '+r.kind+' · '+state);
   if(model)book.modelCheck=true;
 }
 function change(book,i,k,status,operator,evidence,deadline,time=new Date().toISOString()){
   const item=book.items[i];
   if(!item||!Number.isInteger(i)||!Number.isInteger(k)||!jobs[k]||!['已补证','退回','重开','待补证'].includes(status)||item.states[k]==='不涉及')throw Error('任务不存在');
   operator=trim(operator);evidence=trim(evidence);
   if(!operator||operator.length>40||evidence.length<2||evidence.length>180||!/^\d{4}-\d\d-\d\d$/.test(deadline)||!Number.isFinite(Date.parse(deadline))||new Date(deadline).toISOString().slice(0,10)!==deadline)throw Error('请填写岗位代号、期限和凭证编号或原因');
   if(status==='已补证'&&item.certificate&&evidence===item.certificate.source)throw Error('不能复用原缺口凭证，请提供新引用');
   if(status==='已补证'&&k===3&&(book.unknown.length||item.states.slice(0,3).some(x=>x!=='已补证'&&x!=='不涉及')))throw Error('先处理待查行，核对检验、仓库和工艺凭证');
   if(status==='重开'&&item.states[k]!=='已补证')throw Error('仅可重开已补证任务');
   if(status==='已补证'&&book.log.some(x=>x.evidence===evidence&&x.status==='已补证'))throw Error('凭证号已使用，请提供带行号的独立引用');
   function log(k,status,reason){
     book.log.push({seq:book.log.length+1,time,lot:item.lot,part:item.part,job:jobs[k],from:item.states[k],status,operator,evidence:reason,deadline});
     item.states[k]=status
   }
   log(k,status,evidence);
   if(k!==3&&item.states[3]==='已补证')log(3,'重开','上游凭证发生变更，需重新复核')
 }
 function sheet(book){
   const quote=x=>'"'+String(x??'').replace(/^[\s]*[=+@-]/,"'$&").replace(/"/g,'""')+'"';
   const ledger=new Map();
   for(const z of book.log)ledger.set(JSON.stringify([z.lot,z.part,z.job]),z);
   const detail=x=>jobs.flatMap(job=>{const z=ledger.get(JSON.stringify([x.lot,x.part,job]));return [z?.operator,z?.deadline,z?.evidence]});
   return [['批次','件号','测量行号','采集编号与凭证',...jobs,'处置权限','原件版本','补证要求',...jobs.flatMap((n,i)=>['代号','期限','引用'].map(k=>n.slice(0,2)+k))],...book.items.map(x=>[x.lot,x.part,x.lines.join(' / '),x.events.join(' / '),...x.states,'仅补证',x.certificate?.rev,x.certificate?.reason,...detail(x)]),...book.unknown.map(i=>['待查','待查',i,'信息不全',...jobs.map(()=>'待核'),'不能排除',...Array(14).fill('')])].map(row=>row.map(quote).join(',')).join('\r\n')
 }
 function restore(o,r,saved){
   const book=create(o,r);
   if(!saved||o.id!==saved.id||!Array.isArray(saved.log)||saved.log.length>10000)throw Error('记录与工单不匹配');
   if(saved.input!==book.input)throw Error("读数、版本或原件有变动，不能沿用交接记录。请单独导入新工单。");
   if(saved.modelCheck===true)attach(book,o,r,true);
   const lookup=new Map(book.items.map((x,i)=>[JSON.stringify([x.lot,x.part]),i]));
   let j=0;
   while(j<saved.log.length){
     const x=saved.log[j],i=lookup.get(JSON.stringify([x.lot,x.part]));
     if(typeof x.time!=='string'||!Number.isFinite(Date.parse(x.time)))throw Error('时间记录无效');
     change(book,i,jobs.indexOf(x.job),x.status,x.operator,x.evidence,x.deadline,x.time);
     if(book.log.length<=j)throw Error('缺少变更记录');
     j=book.log.length
   }
   if(JSON.stringify(saved)!==JSON.stringify(book))throw Error('批件范围、原件编号或变更记录不一致');
   return book
 }
 function packet(order,handoff){
   if(snapshot(order)!==handoff.input)throw Error('检测到工单变化，需重新核验');
   return JSON.stringify({version:'23.0',order,handoff,approved:false})
 }
 return {attach,prepare,parseCSV,csv,create,restore,change,sheet,jobs,packet}
})();
if(typeof module!=='undefined')module.exports=Flow;
