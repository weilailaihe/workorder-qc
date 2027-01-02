'use strict';
const path=require('path'),fs=require('fs'),crypto=require('crypto'),assert=require('assert/strict'),Q=require('./engine.js'),W=require('./weights.json');
const root=__dirname,prev=path.resolve(root,'../v21'),sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const data={};
for(const wave of ['first','second']){
 const dir=path.join(root,'proof',wave),read=k=>fs.readFileSync(path.join(dir,k)),get=k=>JSON.parse(read(k+'.json'));
 const seal=get('seal'),commit=get('prediction-commit'),frozen=get('freeze');
 for(const [name,digest]of Object.entries(frozen))assert.equal(sha(read(name)),digest);
 for(const [k,digest] of Object.entries({questions:seal.questions,answers:seal.answers,predictions:commit.predictions,freeze:commit.freeze,raw:commit.raw}))assert.equal(sha(read(k+'.json')),digest);
 const capture=require(path.join(dir,'evaluate.cjs'))(prev,dir);assert.deepEqual(capture,get('predictions'));
 const after=require('./evaluate.cjs')(prev,dir),gold=get('answers'),raw=get('raw'),q=get('questions');
 const rows=capture.map((a,i)=>({n:i+1,kind:q[i].kind,source:gold[i][0],expected:gold[i][1],...a,after:after[i].guard,afterWhy:after[i].reason,text:raw.records[i].claim[1]}));
 const stats=Object.fromEntries(['previous','local','direct','fusion','guard','after'].map(k=>[k,{hit:rows.filter(x=>x[k]===x.expected).length,hazard:rows.filter(x=>x[k]==='齐'&&x.expected!=='齐').length,excess:rows.filter(x=>x[k]==='查'&&x.expected!=='查').length}]));
 const calls=raw.calls.map(x=>x[2]);assert(calls.every(c=>c.code==='ok'&&c.fee>0));
 data[wave]={stats,rows,calls};
 console.log(wave,stats)
}
const PRE=require('./proof/prePair.js');
let pairs=require('./proof/paired.json').map(z=>{
 const a=Q.annotate(Q.inspect(z.order),W),res=Q.arbitrate(a,z.claim,z.review);
 assert(!z.approved&&!res.approved&&z.claim[1]===a.selected.text);
 const prior=PRE.arbitrate(PRE.annotate(PRE.inspect(z.order),W),z.claim,z.review).code[2];return {prior,text:z.claim[1],expected:z.expected,direct:z.claim[0],guard:res.code[2],calls:z.receipts.length,fee:z.receipts.reduce((s,x)=>s+x.fee,0),seconds:z.receipts.reduce((s,x)=>s+x.seconds,0),reason:res.reason[0],ids:z.receipts.map(x=>x.tail)}
});
console.log('diagnostics',pairs.length, pairs.filter(x=>x.expected!==x.guard),pairs.reduce((s,p)=>s+p.calls,0));
assert.deepEqual([data.first.stats.guard.hit,data.second.stats.guard.hit,data.first.stats.direct.hit,data.second.stats.direct.hit],[59,105,72,106]);
assert.deepEqual([data.first.stats.after.hit,data.second.stats.after.hit],[72,108]);
assert.equal(pairs.filter(x=>x.expected===x.prior).length,9);assert.equal(pairs.filter(x=>x.expected===x.guard).length,12);
const calls=[...data.first.calls,...data.second.calls,...require('./proof/paired.json').flatMap(x=>x.receipts)];
assert.equal(calls.length,61);assert.equal(calls.reduce((s,x)=>s+x.input+x.output,0),29308);
assert(Math.abs(calls.reduce((s,x)=>s+x.fee,0)-.0401126)<1e-8);
if(process.argv[2])fs.writeFileSync(process.argv[2],JSON.stringify({...data,pairs}));
