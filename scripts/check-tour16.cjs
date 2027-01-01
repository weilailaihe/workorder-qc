/* Offline contract for the exact inline arithmetic and public receipts in the portable demo.
   Standard Node only. No browser, network, dependency installation, or execution of page events. */
const fs = require('node:fs'), path=require('node:path'),assert=require('node:assert/strict');
const text=fs.readFileSync(path.join(__dirname,'..','docs','experience16.html'),'utf8');
const root=JSON.parse(text.split('type="application/json">')[1].split('</script>')[0]);
const source=text.split('<script>')[1].split('</script>')[0];
new Function(source);
const start=source.indexOf('function um('),end=source.indexOf('const home=');
assert(start>0&&end>start);
const {um,state,compute}=new Function("'use strict';"+source.slice(start,end)+"\nreturn {um,state,compute};")();
for (const s of ['18.0481','?','','Infinity','-','1e3','18,048','18.','18 048']) assert.equal(um(s),null);
assert.equal(um('18.049'),18049);
assert.equal(um('-0.026'),-26);
assert.equal(um('1.1','um'),null);
assert.equal(state(null,10,20),'缺');
for(let i=1;i<100000;i+=3){
  for(const [z,want] of [[i-1,'外'],[i,'边'],[i+1,'内'],[i+35,'内'],[i+36,'边'],[i+37,'外']]){
    assert.equal(state(z,i,i+36),want);
  }
}
const records=root.pairs.flatMap(p=>p.reference.map((r,i)=>{
 const v=compute(r),d=compute(p.direct.rows[i]),t=compute(p.deliberate.rows[i]);
 assert.equal(v.checked,r[6]);
 for(const key of ['key','lo','hi','v','u']){
   assert.equal(d[key],v[key]);assert.equal(t[key],v[key]);
 }
 return {gold:v.checked,regular:d.reply,local:d.checked,deep:t.reply};
}));
const pairs=root.report.paired;
assert.equal(records.length,pairs.direct.points);
for(const [k,value] of [['regular',pairs.direct.modelCorrect],['local',pairs.direct.recheckCorrect],['deep',pairs.deliberate.modelCorrect]]){
 assert.equal(records.filter(r=>r[k]===r.gold).length,value);
}
assert.equal(records.filter(r=>r.regular==='内' && ['边','外'].includes(r.gold)).length,pairs.direct.modelFalseInside);
const first=root.pairs.find(p=>p.index===16);
assert.deepEqual(compute(first.direct.rows[0]),{key:'M01',u:'mm',lo:18049,hi:18085,v:18048,reply:'内',checked:'外'});
assert.equal(root.receipts.length,3);
for(const t of root.receipts){
 assert.equal(t.release,false);assert.equal(t.orderUnchanged,true);assert.equal(t.trace.http,200);
 assert.equal(t.items.length,8);assert(t.items.every(row=>row.note && row.section>=1 && row.section<=8));
}
console.log('Checked',records.length,'paired points, 199998 arithmetic comparisons and three locked 8D records');
