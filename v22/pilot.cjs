'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),t=require('./trial.js');
const median=x=>{let y=x.slice().sort((a,b)=>a-b),i=Math.floor(y.length/2);return !y.length?null:y.length%2?y[i]:(y[i-1]+y[i])/2};
function evaluate(inputs){
 const ids=new Set(),participants=[];
 for(const a of inputs){
  assert(a.study==='QC22-cross-over'&&a.rounds===6&&a.rows.length===12,'仅纳入完成六对任务的记录');
  const {role,seq}=a.rows[0];assert(Number.isInteger(seq)&&seq>0&&seq<=999&&!ids.has(seq));ids.add(seq);
  const rec={seq,role,missing:[0,0],extra:[0,0],rework:[0,0],wrongCount:[0,0],interruptedPairs:0,pairedSecondsSaved:[],used:0};
  const totals=[];
  a.rows.forEach((x,j)=>{
    const k=+(x.group==='辅助组'),pair=Math.floor(j/2)+1;
    assert.equal(k,+( (seq+j+pair-1)%2===0));assert.equal(x.group,['表格组','辅助组'][k]);
    assert(x.seq===seq&&x.role===role&&x.order===j+1&&x.pair===pair);
    assert([x.seconds,x.elapsed,x.handoffSeconds,x.rework].every(y=>Number.isFinite(y)&&y>=0));
    assert(Number.isInteger(x.rework)&&Math.abs(x.seconds-x.elapsed-x.handoffSeconds)<1e-5);
    const q=t.work(1000+Math.floor((seq-1)/2)*12+j);
    const g=t.reference(q),got=new Set(x.response);
    assert.equal(q.id,x.caseId);assert.deepEqual(g.parts,x.expected);
    rec.missing[k]+=g.parts.filter(x=>!got.has(x)).length;
    rec.extra[k]+=x.response.filter(p=>!g.parts.includes(p)).length+x.response.length-got.size;
    rec.wrongCount[k]+=+(x.count!==g.rows);rec.rework[k]+=x.rework;rec.used+=+(k&&x.used);
    totals[k]=x.seconds;
    if(j%2){if(x.interrupted||a.rows[j-1].interrupted)rec.interruptedPairs++;
    else rec.pairedSecondsSaved.push(totals[0]-totals[1])}
  });
  rec.medianSeconds=median(rec.pairedSecondsSaved);
  participants.push(rec)
 }
 const eligible=participants.filter(x=>['检验员','质量工程师'].includes(x.role)&&x.pairedSecondsSaved.length===6&&x.used===6);
 const seconds=median(eligible.map(x=>x.medianSeconds));
 return {participants,eligible:eligible.length,medianSeconds:seconds,
  breakEvenSeconds:(799+3000/12+300*.015)*3600/(300*80),
  noAddedErrors:eligible.length>0&&eligible.every(x=>!x.missing[1]&&!x.extra[1]&&!x.wrongCount[1]),
  scope:'匿名自报角色，只计量具清单，不能据此推断整单工时或采购意愿'}
}
if(require.main===module)console.log(JSON.stringify(evaluate(process.argv.slice(2).map(x=>JSON.parse(fs.readFileSync(x)))),null,2));
module.exports=evaluate;
