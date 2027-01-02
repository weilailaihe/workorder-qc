const t=require('./trial.js'),evaluate=require('./pilot.cjs'),assert=require('node:assert/strict');
// Unit-test values only, never write as participant data.
const rows=Array.from({length:12},(_,j)=>{
 const o=t.work(1000+j),g=t.reference(o),pair=Math.floor(j/2)+1,assisted=(j+pair)%2===0;
 return {role:'开发者自测',seq:1,order:j+1,pair,group:assisted?'辅助组':'表格组',used:assisted,caseId:o.id,seconds:2,elapsed:1,handoffSeconds:1,rework:0,count:g.rows,response:g.parts,expected:g.parts,interrupted:false}
});
let a={study:'QC22-cross-over',rounds:6,rows},r=evaluate([a]);
assert.equal(r.eligible,0);assert.equal(r.medianSeconds,null);assert.equal(r.participants[0].pairedSecondsSaved.length,6);assert.equal(r.participants[0].medianSeconds,0);
assert.equal(Math.round(r.breakEvenSeconds),158);console.log('paired pilot check passed');
