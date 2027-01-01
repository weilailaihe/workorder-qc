/* Verify the embedded per-report figures against the published ledgers. No downloads. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'..'),dir=path.join(root,'docs'),html=fs.readFileSync(path.join(dir,'audit16.html'),'utf8');
const js=html.split('<script>')[1].split('</script>')[0];new Function(js);
const data=JSON.parse(html.split('type="application/json">')[1].split('</script>')[0]);
const {stats,has,classify,numbers,evidence}=new Function("'use strict';"+js.slice(js.indexOf('const $='),js.indexOf('const db='))+"const dlist=a=>a.join(' ');"+js.slice(js.indexOf('const delta='),js.indexOf('let active,'))+js.slice(js.indexOf('function numbers('),js.indexOf('function draw('))+'return {stats,classify,has,numbers,evidence};')();
const digest=crypto.createHash('sha256').update(fs.readFileSync(path.join(root,'freeze14.json'))).digest('hex');
assert.equal(digest,data[0].digest);
const pub=name=>JSON.parse(fs.readFileSync(path.join(dir,'evidence16/checks',name+'.json'),'utf8'));
const docs=data[0].rows.map(r=>classify(r,false)),old=data[0].rows.map(r=>classify(r,true));
assert.deepEqual(stats(docs),[2160,2160,2152,8,0,0]);
assert.equal(stats(old)[1],2154);
assert.equal(old.filter(r=>has(r,'changed',3)).length,12);
assert.equal(old.filter(r=>has(r,'extra',3)).length,0);
assert.equal(old.filter(r=>has(r,'miss',3)).length,6);
assert.equal(docs.filter(r=>has(r,'open',0)).length,8);
const byId=new Map(docs.map(r=>[r.id,r]));
for(const r of docs){
 assert.equal(r.text.length,8);assert.ok(evidence(r).includes('首检原表'));
 if(r.mate)assert.equal(byId.get(r.mate).mate,r.id);
 for(const row of r.sheet)for(const v of row)assert.match(v,/^\d+(?:\.\d{1,3})?$/);
}
const summary=pub('summary'),used=new Set();
for(const k of Object.keys(summary).filter(k=>!['historical','transfer-M','previous19','previous128'].includes(k))){
 const pack=pub(k);assert.equal(pack.code,digest);
 const folder=path.join(root,'scripts','fixtures16',k);
 const fixture=name=>JSON.parse(fs.readFileSync(path.join(folder,name+'.json'),'utf8'));
 const ref=fixture('references'),qs=fixture('questions'),orig=k==='switch-E-key2'?fixture('original'):{};
 pack.rows.forEach((rec,j)=>{const row=byId.get(rec.id),q=qs[j];
 assert.equal(q.id,rec.id);assert.deepEqual(row.sheet,q.rows);assert.deepEqual(row.text,q.draft);
 assert.deepEqual(row.v,rec.risks);assert.deepEqual(row.o,rec.open);assert.deepEqual(row.ref,ref[rec.id]);
 assert.equal(row.neural,rec.route==='local');
 if(k==='switch-E-key2')assert.deepEqual(row.old||row.ref,orig[rec.id]);
 used.add(rec.id)});
}
assert.equal(used.size,2160);
if(!process.argv.includes('--preview'))assert.equal(data.length,5);
for(const [i,k] of ['historical','transfer-M','previous19','previous128'].entries()){
 if(!data[i+1])break;
 const pack=pub(k),rows=data[i+1].rows.map(r=>classify(r,false)),s=summary[k].summary;
 assert.equal(pack.code,k==="historical"||k.startsWith("previous")?digest:"044091f0633493087bf29eb66f5791baa47e89365008cdc4cf7a9fed54790f52");assert.deepEqual(stats(rows),[s.n,s.exact,s.strict,s.pending,s.miss,s.extra]);
 rows.forEach((r,j)=>{const x=pack.rows[j];assert.equal(r.text,undefined);assert.equal(r.sheet,undefined);
 assert.deepEqual(r.ref,x.ref);assert.deepEqual(r.o,x.open);assert.deepEqual(r.v,x.risks);assert.equal(r.neural,x.route==='local');
 assert.ok(evidence(r).includes('脱敏段号'))});
}
console.log('Ledger matches all rows. Suites, exact, strict, pending, missing, extra:');
for(const d of data)console.log(d.title,...stats(d.rows.map(r=>classify(r,false))));

// The three development builds use identical inputs and reference order in each ledger.
if(!process.argv.includes('--preview')){
 const history=JSON.parse(fs.readFileSync(path.join(dir,'evidence16','iterations.json'),'utf8'));
 for(const k of ['historical','transfer-M']){
  const ref=pub(k),p=history[k],versions=p.versions;
  assert.deepEqual(versions.map(a=>a.phase),(k==='historical'?['k','m','n']:['k','m']));
  const rows=versions.map(v=>{
   assert.equal(v.inputs,ref.inputs);assert.equal(v.refs,ref.refDigest);
   assert.equal(v.groups,versions[0].groups);assert.equal(v.rows.length,ref.rows.length);
   const records=v.rows.map(([a,b],i)=>classify({ref:ref.rows[i].ref,v:a,o:b},false)),c=v.counts;
   assert.deepEqual(stats(records),[c.n,c.exact,c.strict,c.pending,c.miss,c.extra]);
   return records;
  });
  assert.equal(versions.at(-1).code,ref.code);assert.equal(versions.at(-1).predictionDigest,ref.predictionDigest);
  assert.deepEqual(versions.at(-1).rows,ref.rows.map(r=>[r.risks,r.open]));
  for(const m of ['exact','strict']){
   const counts={kept:0,gained:0,lost:0,bothDiffer:0};
   rows[0].forEach((r,i)=>{const b=rows.at(-1)[i][m];counts[r[m]?(b?'kept':'lost'):(b?'gained':'bothDiffer')]++});
   assert.deepEqual(counts,p.firstToLast[m]);
  }
  console.log('Development history OK',k);
 }
}
