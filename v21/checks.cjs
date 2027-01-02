const assert=require('node:assert/strict'),Q=require('./engine.js'),S=require('./scope.js'),D=require('./samples.json'),W=require('./weights.json'),P=require('./replays.json');
function calc(i,mut=()=>{}){
 let o=structuredClone(D[i]);mut(o);
 const r=S(o,Q.annotate(Q.inspect(o),W),Q);
 assert(!r.approved);return r
}
let first=calc(0);
assert.deepEqual(first.code.slice(0,2),[1,1]);assert.equal(first.lines[0].e,20004);assert.equal(first.lines[0].lo,20005);
assert.equal(calc(1).code[0],1);
assert.equal(calc(1,o=>o.rows[0].repeat='20.025').lines[0].repeatBad,true);
assert.equal(Q.um('20004','μm'),20004);assert.equal(Q.um('0.1','in'),2540);assert.equal(Q.um('20.0041'),null);
assert.equal(calc(0,o=>o.rows[0].event='20.005').lines[0].limit,true);
assert.equal(calc(0,o=>o.rows[0].independent=false).code[1],1);
assert.equal(calc(2).trace.affectedParts,5);assert.equal(calc(2).batches.length,3);assert.equal(calc(2).trace.priority,5);
assert.equal(calc(2,o=>o.alert.to=404).trace.priority,1);
assert.equal(calc(2,o=>delete o.rows[0].time).trace.unknownRows.length,1);
assert.equal(calc(2,o=>o.rows[1].source=o.rows[0].source).lines[0].error,true);
assert.equal(calc(3,o=>o.notes.find(a=>a.seq===20).role='仓库').code[2],'查');
assert.equal(calc(3,o=>o.notes.find(a=>a.seq===20).form='撤回').code[2],'缺');
assert.equal(calc(0,o=>o.notes.push({...o.notes[1]})).selected,null);
assert.equal(calc(0,o=>delete o.notes[1].rev).code[2],'查');
assert.equal(Q.fuse(first,['齐','伪造原文','任务'],null).valid,false);
assert.equal(Q.fuse(first,null,null).code[2],'查');
for(const {order,claim,ref,receipts} of Object.values(P)){
 const r=Q.annotate(Q.inspect(order),W),z=Q.fuse(r,claim,ref);
 assert(z.valid&&!z.approved);assert(r.selected.text.includes(z.quote));assert(receipts[0].fee>0)
}
console.log('scope, provenance, precision, evidence and model fallback passed');
const reconcile=require('./reason.js'),vol=require('./scale.js')(D[2]),lg=S(vol,Q.annotate(Q.inspect(vol),W),Q);
assert.deepEqual([lg.trace.records,lg.trace.priority,lg.trace.affectedParts,lg.batches.length],[10000,126,42,3]);
const old=P[3],nov=old.revision,review=calc(3);
assert.equal(Q.fuse(review,old.claim,old.ref).code[2],'缺');
assert.equal(reconcile(review,nov.claim,nov.ref).code[2],'齐');
assert(!reconcile(review,nov.claim,nov.ref).approved);
assert(!reconcile(review,null,null).valid);
assert.equal(reconcile(review,['齐',nov.claim[1],'原件','1011'],null).code[2],'缺');
assert.equal(reconcile(review,['齐',nov.claim[1],'原件','2222'],null).code[2],'查');
assert.equal(reconcile({...review,counter:true},nov.claim,null).code[2],'查');
const log=require('./proof/legacy-results.json');
assert.equal(log.rows.length,9472);
for(const row of log.rows)assert.deepEqual(Q.regression(row.slice(0,5)).answer,row[5]);
console.log('v21-B checklist, 10000 events and 9472 archived records passed');

const trial=require('./trial.js');
for(let s of [1000,1001,1999]){
 const data=trial.work(s),g=trial.reference(data),r=S(data,Q.inspect(data),Q);
 assert.equal(r.trace.priority,g.rows);
 assert.equal(r.trace.affectedParts,g.parts.length);
 assert.deepEqual([...new Set(r.trace.gaugeRows.map(i=>data.rows[i-1].lot+'/'+data.rows[i-1].part))].sort(),g.parts)
}
