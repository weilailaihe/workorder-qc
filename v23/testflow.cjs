'use strict';
const assert=require('node:assert/strict'), Q=require('./engine.js'),F=require('./flow.js'),S=require('./scope.js'),W=require('./weights.json'),samples=require('./samples.json'),wide=require('./scale.js');
const inspect=o=>S(o,Q.annotate(Q.inspect(o),W),Q);
function stock(j,fun=()=>{}){let o=structuredClone(samples[j]);fun(o);return o}
for(const [j,text]of [[0,'质量主管拒签，检验报告注明验证有效。'],[1,'全批逐件复验，100件中99件合格。'],[3,'客户书面批准全批无条件让步，随后取消。']]){
 let o=stock(j,x=>x.notes.find(n=>n.seq===20).text=text),r=inspect(o);
 assert.equal(r.code[2],'缺');
 for(const y of [Q.fuse(r,['齐',text,'原件'],['无反证',text]),Q.arbitrate(r,['齐',text,'原件'],['1111',text]),require('./reason.js')(r,['齐',text,'原件','1111'],['无反证',text])]){
  assert.equal(y.code[2],'缺');assert(!y.approved)
 }
}
const vol=wide(stock(2)),r=inspect(vol),book=F.create(vol,r);
const filtered=vol.rows.map((a,i)=>[a,i+1]).filter(([a])=>a.gauge.trim()==='G6'&&a.time>=1&&a.time<=504);
const ref=[...new Set(filtered.map(([a])=>a.lot+'/'+a.part))].sort();
assert.deepEqual(book.items.map(x=>x.lot+'/'+x.part).sort(),ref);
assert.deepEqual(book.items.flatMap(x=>x.lines).sort((a,b)=>a-b),filtered.map(z=>z[1]));
assert.equal(ref.length,42);assert.equal(book.items.flatMap(x=>x.lines).length,126);
assert.equal(F.sheet(book).split('\r\n').length,43);
for(const n of [0,40,41]){
 const mark=(k,status='已补证')=>F.change(book,n,k,status,'J01',n+'-DOC-'+k,'2027-01-05');
 assert.throws(()=>mark(3));[0,1,2,3].forEach(x=>mark(x));mark(0,'退回');assert.equal(book.items[n].states[3],'重开');assert.throws(()=>mark(0));mark(1,'重开')
}
assert.equal(book.log.length,21);assert.equal(book.items[1].states[0],'待核');assert.equal(book.approved,false);
let o=stock(1,x=>{Object.assign(x.rows[0],{repeat:'20016',repeatUnit:'um',event:'20004',eventUnit:'μm'})});
let restored=F.prepare(F.parseCSV(F.csv(o)));assert.equal(restored.notes.length,0);assert.equal(inspect(restored).code[2],'查');
assert.equal(inspect(restored).lines[0].e,20004);assert.equal(restored.rows[0].repeatUnit,'um');assert.equal(inspect(restored).lines[0].repeatBad,undefined);
for(let a of [stock(2,x=>x.rows[0].gauge+=' '),stock(2,x=>x.alert.gauge=' G6  ')])assert.equal(inspect(a).trace.affectedParts,5);
let bad=stock(2,x=>x.alert.gauge='   ');assert.equal(inspect(bad).trace.unknownRows.length,bad.rows.length);
assert.equal(F.create(bad,inspect(bad)).unknown.length,bad.rows.length);
const x=F.parseCSV(F.csv(vol));assert.deepEqual(x.alert,vol.alert);assert.deepEqual(F.create(x,inspect(x)).items,F.create(vol,r).items);
assert.throws(()=>F.prepare(stock(0,o=>o.rows.forEach(r=>r.part='外件'))));
assert.throws(()=>F.csv(stock(0,o=>o.rows[0].source='=1+1')));
assert.throws(()=>F.parseCSV(F.csv(vol).replace('G6,1,504','G6,2,504')));
assert.equal(Q.um(1,'toString'),null);
const summaries=[['签批主体替换',0,n=>n.role='车间'],['原件换为抄件',1,n=>n.form='抄件'],['批准撤回',3,n=>n.form='撤回'],['原件编号为空',2,n=>n.source=' ']];
let nTests=0;
for(let [name,j,mut] of summaries){
 const o=stock(j,a=>mut(a.notes.find(n=>n.seq===20))),r=inspect(o),text=r.selected.text;
 const q=Q.arbitrate(r,['齐',text,'核验'],['1111',text]);assert.notEqual(q.code[2],'齐');nTests++
}
console.log(JSON.stringify({batch:r.batches.length,lines:filtered.length,parts:ref.length,linked:true,updates:book.log.length,wrongRoleOrDocument:nTests,riskExamples:3,csv:'measurement only'}))

const saved=structuredClone(book);
assert.deepEqual(F.restore(vol,r,saved),book);
saved.log[0].lot='XXX';assert.throws(()=>F.restore(vol,r,saved));
const forged=structuredClone(book);forged.approved=true;assert.throws(()=>F.restore(vol,r,forged));

const a0=stock(0),b0=F.create(a0,inspect(a0));
for(let k=0;k<4;k++)F.change(b0,0,k,'已补证','Q7','X-'+k,'2027-01-08');
for(const modify of [o=>o.rows[0].event='20.039',o=>o.rows[0].min='20.007',o=>o.notes[0].text+='更正',o=>o.rev+='b',o=>o.rows[0].eventUnit='um']){
 const a=stock(0,modify);assert.throws(()=>F.restore(a,inspect(a),b0))
}
assert.deepEqual(F.restore(a0,inspect(a0),JSON.parse(JSON.stringify(b0))),b0);

const full=F.create(vol,r);
for(let i=0;i<42;i++)for(let j=0;j<4;j++)F.change(full,i,j,'已补证','QC01','ID-'+i+'-'+j,'2027-01-08');
const pkg=F.packet(vol,full),len=Buffer.byteLength(pkg,'utf8');
const limit=Number(require('fs').readFileSync(__dirname+'/app.js','utf8').match(/if\(f.size>(\d+)/)[1]);
assert(len<limit);
const received=JSON.parse(pkg),restoredBook=F.restore(received.order,inspect(received.order),received.handoff);
assert.deepEqual(restoredBook,full);console.log('handoff bytes',len,'limit',limit,'tasks',restoredBook.log.length);
