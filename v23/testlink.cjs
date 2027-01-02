'use strict';
const assert=require('node:assert/strict'),make=require('./link23');
const key=['A','QC','K','R'],r=['one',...key,22,'留存'],s=['two',...key,7,'旧文'];
const hit=(rows,asked=key)=>make(rows)(asked).hit;
assert.deepEqual(hit([s,r]),r);
assert.deepEqual(hit([r,s]),r);
assert.equal(hit([r,['tie',...key,22,'不同意见']]),null);
assert.equal(hit([r,['one',...key,20,'编号复用']]),null);
assert.equal(hit([r,['one','B',...key.slice(1),0,'异批']]),null);
assert.equal(hit([r],['B',...key.slice(1)]),null);
for(let j=0;j<4;j++){
 const fields=key.slice();fields[j]+='-b';
 assert.deepEqual(hit([r,['new',...fields,460,'异件']]),r)
}
for(const bad of [null,NaN,-1,Infinity,1.1,'23',9007199254740992])
 assert.equal(hit([r,['bad',...key,bad,'登记未明']]),null);
for(let j=0;j<7;j++){
 const a=s.slice();a[j]=' ';
 assert.equal(hit([r,a]),null);
}
assert.throws(()=>hit([[3,4]]));
assert.throws(()=>hit([r],['A','QC',null,'R']));
assert.throws(()=>make(Array(50001).fill(r)));
const bulk=Array.from({length:50000},(_,j)=>['id-'+j,...key,j,'原件']);
assert.deepEqual(hit(bulk),bulk.at(-1));
const k=['A','B|C','D','E'];
assert.equal(hit([['2',...k,12,'文档']],['A|B','C','D','E']),null);
console.log('Source selection, ties, repeated IDs, malformed inputs, size limit OK');

const fs=require('node:fs'),path=require('node:path');
const page=path.join(__dirname,'../docs/v23/wide.html');
const data=fs.readFileSync(page,'utf8').split('<script>const DATA=')[1].split(';</script>')[0];
const t=JSON.parse(data).trial;
assert.ok(t&&t.rows.length===3400);
assert.ok(fs.readFileSync(page,'utf8').includes("el('match').onclick=lookup;"));
const ctx=require('node:vm').createContext({structuredClone,TextEncoder,TextDecoder});
for(const f of ['field/engine.js','scale.js','field/scope.js','field/chain.js','recheck.js'])
 require('node:vm').runInContext(fs.readFileSync(path.join(__dirname,f),'utf8'),ctx);
for(const pair of [null,['20.004','mm'],['20004','um'],['20.005','mm'],['20.014','mm'],['20.014','']]){
 const v=ctx.testReading(t,pair);
 assert.equal(v.removed.length,0);
 assert.equal(v.approved,false);
 assert.deepEqual(JSON.parse(JSON.stringify(v.added)),pair&&!(pair[0]==='20.014'&&pair[1])?[t.rows[t.k].slice(0,2)]:[]);
}
console.log('Six whole-table replays, including a reused serial across batches, are consistent.');
