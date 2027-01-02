/* Two-channel shift check. A separately obtained full digest identifies an expected file, not its author. */
'use strict';
const Shift=(()=>{
 const C=typeof module==='undefined'?Chain:require('./chain'),H=typeof module==='undefined'?Handoff:require('./handoff');
 function code(text){
  const id=String(text??'').trim().toLowerCase();
  if(!/^[0-9a-f]{64}$/.test(id))throw Error('请从交班记录粘贴完整 64 位核对值');
  return id
 }
 async function receive(file,text){
  const want=code(text);
  if(file?.schema!=='QC23-compact'||file.checksum!==want)throw Error('不是约定版本，请核对班次和原件。当前内容已保留。');
  return H.read(file)
 }
 function statement(s,id){
  const t=C.tasks(s);
  return ['交班记录　'+s.data.doc.id+'　原件第 '+(1+s.series.length)+' 版',
    '追查 '+s.a.items.length+' 件，已补证 '+t.filter(x=>x.status==='已补证').length+' 项，重开 '+t.filter(x=>x.status==='重开').length+' 项，主管受阻 '+s.a.items.filter(p=>p.blocked).length+' 件。',
    '请从独立交班记录取得下方核对值。只能校对文件版本，不能核实签发人。',code(id)].join('\n')
 }
 async function drill(base,i=0){
   // An earlier snapshot, an unrelated ticket and a competing update on the same revision.
   const data=C.fixture(base,48+i);
   data.doc.id='SHIFT-'+(7082+i);data.doc.rev='F'+(1+i%3);
   const s=C.initial(data),ids=s.a.items.map(p=>p.id),states=['检验','仓库','工艺','主管'];
   for(let k=0;k<4;k++){
      C.assign(s,ids,k,'OP0'+k,'2027-01-05');
      for(const [j,id]of ids.entries())C.mark(s,id,k,'班前-'+i+'-'+j+'-'+k)
   }
   const target=s.a.items[i%ids.length],key=target.id,k=i%3;
   const other=structuredClone(data);other.doc.id+='-B';
   const old=JSON.parse(await H.wrap(s)),different=JSON.parse(await H.wrap(C.initial(other)));
   const update=structuredClone(data);
   if(k===0)update.doc.rows[target.events[0].i-1].event='20.004';
   if(k===1)update.stock.find(x=>x.part===target.part).id+='-更正';
   if(k===2)update.sign.filter(x=>x.part===target.part).at(-1).state='已撤回';
   C.revise(s,update);
   const sibling=JSON.parse(await H.wrap(s));
   // Assigning a new owner changes only the task log, not the order or revision.
   const who=[0,1,3][k];
   C.assign(s,[key],who,'QT-'+i,'2027-01-07');
   const current=JSON.parse(await H.wrap(s)),broken=structuredClone(current);
   broken.body.log[0].owner='未同步';
   return {files:[sibling,current,old,broken,different],code:current.checksum,statement:statement(s,current.checksum),target,who:states[who]}
 }
 return {receive,statement,drill}
})();
if(typeof module!=='undefined')module.exports=Shift;