/* Test role and transfer invariants under multi-version edits. */
'use strict';
const C=require('./chain'),assert=require('node:assert/strict'),sample=require('./samples.json')[0],fs=require('fs');
let s=C.demo(sample),changed=[],badOutputs=[],unauthorized=0;
function step(name,mut,reset,affected){
 const copy=structuredClone(s.data);mut(copy);
 const n=C.revise(s,copy);
 assert.equal(n,reset,name);assert.equal(s.last.length,affected,name);
 const packet=C.packet(s),rows=C.tasks(s);
 const record={name,n,affected,total:rows.length,done:rows.filter(t=>t.status==='已补证').length,open:rows.filter(t=>t.status==='重开').length,items:s.a.items.length,unknown:s.a.counts['去向不明']};
 assert.equal(s.approved,false);changed.push(record);
}
step('发现遗失三件',d=>{for(let x of d.stock.filter(e=>e.state==='去向不明'))d.return.push({...x,seq:6,state:'在库',id:'FND-'+x.part})},3,3);
assert.equal(s.a.counts['去向不明'],0);
for(let p of s.a.items.slice(-3)){
 assert.throws(()=>C.mark(s,p.id,3,'主管-'+p.part));unauthorized++;
 C.mark(s,p.id,1,'新库-'+p.part);
 C.mark(s,p.id,3,'主管-'+p.part)
}
assert(C.tasks(s).every(t=>t.status==='已补证'));
step('首件采集更正',d=>d.doc.rows[0].event='20.004',3,1);
assert.equal(C.tasks(s).filter(t=>t.status==='已补证').length,165);
assert(s.a.items.slice(1).every(p=>s.tasks.get(p.id).every(t=>t.status==='已补证')));
step('签批单独撤销',d=>d.sign[3].state='已撤回',1,1);
step('件数冲突',d=>d.stock[2].qty=2,2,1);
let current=structuredClone(s.data);
current.alarms[0].to=552;
const added=C.compare(s.a,C.analyze(current)).filter(p=>p.type==='新增');
assert(added.length>0);
let left=s.a.items.length;
let reopened=C.revise(s,current);assert.equal(s.a.items.length,left+added.length);
assert.equal(reopened,0);assert.equal(s.last.length,added.length);changed.push({name:'窗口扩围',added:added.length,affected:s.last.length,n:reopened});
let newId=added[0].id;
C.assign(s,[newId],0,'QC02','2027-01-10');C.mark(s,newId,0,'后续复测');
let shrink=structuredClone(current);shrink.alarms[0].to=504;
C.revise(s,shrink);assert(s.tasks.has(newId));
assert.equal(s.a.items.find(t=>t.id===newId).scope,'移出待确认');
assert.equal(s.tasks.get(newId)[0].owner,'QC02');
assert.equal(s.tasks.get(newId)[0].status,'重开');
assert.throws(()=>C.mark(s,newId,0,'仍未确认重入'));
C.revise(s,current);assert.equal(s.tasks.get(newId)[0].status,'重开');assert.equal(s.tasks.get(newId)[0].ref,'');
assert.throws(()=>C.mark(s,newId,0,'后续复测'));unauthorized++;
const before=C.packet(s);assert.equal(C.packet(C.restore(JSON.parse(before))),before);
let tamper=JSON.parse(before);tamper.series[0].diff[0].changes[0].name='x';assert.throws(()=>C.restore(tamper));
for(let [name,mut]of [['无效时窗',d=>d.alarms[0].from=9900],['重复校准编号',d=>d.alarms.push(d.alarms[0])],['跨单号替换',d=>d.doc.id='Other'],['缺原件序号',d=>d.ship[0].seq=null]]){
 const x=structuredClone(s.data);mut(x);assert.throws(()=>C.revise(s,x));
 assert.equal(C.packet(s),before);badOutputs.push(name);
}
const out={changed,unauthorized,badOutputs,versions:s.series.length+1,bytes:Buffer.byteLength(before),recovery:true};
fs.writeFileSync(__dirname+'/private/versions.json',JSON.stringify(out));console.log(out);
