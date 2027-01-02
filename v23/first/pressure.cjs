'use strict';
const fs=require('fs'),assert=require('assert/strict'),path=require('path'),C=require('./chain'),B=require('./roi'),base=require('./samples.json')[0];
const dir=path.join(__dirname,'private');fs.mkdirSync(dir,{recursive:true});
const ms=t=>+(performance.now()-t).toFixed(2);
const write=(name,x)=>fs.writeFileSync(path.join(dir,name+'.json'),JSON.stringify(x));
const cfg=[300,80,12,7,.015,799,3000];
assert(Math.abs(B(cfg).burden-158.025)<1e-8);assert(Math.abs(B([...cfg,20,15]).burden-850.125)<1e-8);
assert.equal(B([0,...cfg.slice(1)]).burden,null);assert.throws(()=>B([...cfg,101]));
let t=performance.now(),s=C.demo(base),small=ms(t);
assert.deepEqual(Object.values(s.a.counts),[18,7,9,5,3]);assert.equal(s.a.hits.length,126);
write('baseline',s.data);write('tasks',C.tasks(s));
assert.throws(()=>C.mark(s,s.a.items.at(-1).id,3,'补单-9'));
let data=structuredClone(s.data);data.doc.rows[0].event='20.004';assert.equal(C.revise(s,data),3);
assert.deepEqual(C.tasks(s).filter(t=>t.status==='重开').map(t=>t.role),['检验','工艺','主管']);
assert.equal(C.tasks(s).filter(t=>t.status==='已补证').length,162);
let packet=C.packet(s);assert.equal(C.packet(C.restore(JSON.parse(packet))),packet);
let wrong=JSON.parse(packet);wrong.summary[0][1][1].owner='假';assert.throws(()=>C.restore(wrong));
assert.equal(C.tasks(s,'2027-01-09').filter(t=>t.late).length,6);
assert.equal(C.csv(s).split('\r\n').length,169);
const edited=C.tasks(s);write('actualSmall',{parts:s.a.items.map(p=>[p.id,p.place]),hits:s.a.hits,edited,small});
let big=C.fixture(base,50000);
big.alarms.push({gauge:'G6',from:352,to:12777,id:'CAL2'},{gauge:'G2',from:2500,to:24000,id:'CAL3'},{gauge:'G3',from:30002,to:50000,id:'CAL4'});
big.stock.push({...big.stock[0],id:'dup',qty:2});big.ship[0].qty=3;big.sign[1].state='撤回';
for(let i=0;i<50000;i+=593)big.doc.rows[i].gauge='';
for(let i=0;i<50000;i+=823)big.doc.rows[i].time=null;
for(let i=2000;i<50000;i+=471)big.doc.rows[i].cal=false;
for(let i=67;i<50000;i+=939)big.doc.rows[i].event=20.005;
for(let i=10;i<50000;i+=1233)big.doc.rows[i].event=20.004;
for(let i=52;i<50000;i+=2153)big.doc.rows[i].part='';
big.doc.rows[689].source=big.doc.rows[25].source;
write('pressure',big);t=performance.now();const a=C.analyze(big),large=ms(t);
assert(a.items[0].blocked);assert(a.items.some(p=>p.anomaly.includes('数量')));
write('actualBig',{hits:a.hits,unknown:a.doubts,missing:a.exception,ids:a.items.map(p=>p.id),excluded:a.excluded.map(p=>p.id),large});
const fragment=structuredClone(s.series[0].data);
fragment.doc.rows=fragment.doc.rows.slice(0,12);
for(let table of ['stock','ship','return','sign','repair'])fragment[table]=fragment[table].filter(r=>r.part==='P-0001'||r.part==='P-0004');
const init=C.initial(fragment);
for(let k=0;k<4;k++){
 C.assign(init,init.a.items.map(p=>p.id),k,'T'+k,'2027-01-15');
 for(let p of init.a.items)C.mark(init,p.id,k,'TASK'+k+p.id)
}
const seed=C.packet(init),hist={};
t=performance.now();
for(let i=0;i<1024;i++){
 let u=C.restore(JSON.parse(seed)),x=structuredClone(fragment),p=u.a.items[(i>>3)%2],k=i%8,start=9*((i>>3)%2),r=x.doc.rows[start+Math.floor(i/16)%3];
 const other=u.a.items.find(z=>z.id!==p.id).id,tasks=JSON.stringify(u.tasks.get(other)),at=e=>e.part===p.part;
 switch(k){
 case 0:r.event=(20030+i)/1000;break;
 case 1:r.source+='-replacement'+i;break;
 case 2:x.stock.find(at).id+='v'+i;break;
 case 3:x.sign.filter(at).at(-1).state='待核'+i;break;
 case 4:x.repair.push({...x.stock.find(at),seq:8,id:'R'+i,state:'返工'});break;
 case 5:r.time=null;break;
 case 6:r.cal=false;break;
 case 7:r.eventUnit='um';break
 }
 const expected=[[0,2,3],[0,1,2,3],[1,3],[3],[0,1,2,3],[0,1,2,3],[0,2,3],[0,2,3]][k];
 assert.equal(C.revise(u,x),expected.length);
 assert.deepEqual(u.last[0].jobs,expected);assert(u.last[0].changes.length);
 assert.equal(tasks,JSON.stringify(u.tasks.get(other)));assert.equal(u.approved,false);
 assert.equal(C.packet(C.restore(JSON.parse(C.packet(u)))),C.packet(u));hist[k]=(hist[k]||0)+1
}
let shift=structuredClone(fragment);shift.alarms[0].from=5;shift.alarms.push({id:'PLUS',gauge:shift.doc.rows[3].gauge,from:4,to:4});
let diff=C.compare(init.a,C.analyze(shift));assert(diff.some(x=>x.type==='新增'));assert(diff.some(x=>x.type==='移出待确认'));
write('changes',{hist,elapsed:ms(t),before:165,after:162,untouchedParts:41,affectedRoles:[0,2,3],recovered:1024,example:s.last});
console.log({small,large,states:hist,hit:a.hits.length,parts:a.items.length})
