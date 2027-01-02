'use strict';
const A=require('node:assert/strict'),Lab=require('./lab'),lex=require('./lexicon.json'),w=require('./weights.json');
const out={pairs:0,script:0,tool:0,labels:0};
for(let seed=0;seed<96;seed++){
 const d=Lab.input(seed),y=Lab.truth(seed);
 for(const o of [d.doc,d.revision]){
  const z=Lab.tool(o,w,lex,d.doc),x=Lab.baseline(o);
  A.deepEqual([...z.reopen].sort(),[...x.reopen].sort());
  const ok=t=>t.source===y.source&&t.read===(o===d.doc?'':y.read);
  out.script+=+ok(x);out.tool+=+ok(z);out.labels+=+(z.hint===y.state);
  if(z.hint!==y.state&&seed<8)console.log('mismatch',seed,y.state,z.hint,z.text,z.why)
 }
 const complete={...y,roles:'检验、工艺、主管',owner:'Q'+(seed+3)};
 A.equal(Lab.outcome(seed,complete).length,0);
 for(const k of Object.keys(complete))A.deepEqual(Lab.outcome(seed,{...complete,[k]:''}),[k]);
 out.pairs++;
}
console.log(out);A.equal(out.tool,192);A.equal(out.script,192);A.equal(out.labels,192);
const econ=Lab.economics(300,80,300,15,1049,.015,.2);
A.equal(econ.net,-733.5);A.ok(Math.abs(econ.minimum-0.5492857142857143)<1e-8)
