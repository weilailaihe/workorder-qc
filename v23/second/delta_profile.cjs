// Matched end-to-end changes on the 10k dataset. stdin is an array of explicit mutation descriptors.
const C=require('./chain'),fs=require('fs'),assert=require('node:assert/strict');
const base=require('./samples.json')[0],defs=JSON.parse(fs.readFileSync(0,'utf8')),out=[];
for(let group of defs){
 let s=C.demo(base),d=structuredClone(s.data);
 for(let [source,row,k,value] of group){(source==='reading'?d.doc.rows:d[source])[row][k]=value}
 let start=performance.now();C.revise(s,d);
 let jobs=C.tasks(s).filter(t=>t.status==='重开').map(t=>[t.id,t.role]),ms=performance.now()-start;
 let p=C.packet(s);assert.equal(C.packet(C.restore(JSON.parse(p))),p);
 out.push({jobs,ms,bytes:Buffer.byteLength(p)})
}
console.log(JSON.stringify(out))
