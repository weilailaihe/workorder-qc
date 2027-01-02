const assert=require('assert/strict'),E=require('./exchange'),C=require('./chain'),o=C.fixture(require('./samples.json')[0]);
const fs=require('fs'),path=require('path'),dir=path.join(__dirname,'private','csv');fs.mkdirSync(dir,{recursive:true});
let tables={};
for(let k in E.headers){
 tables[k]=E.table(o,k);fs.writeFileSync(path.join(dir,k+'.csv'),tables[k])
}
const d=E.load(tables,'生产单号测试'),s=C.initial(d);
assert.deepEqual(s.a.counts,C.analyze(o).counts);
assert.equal(s.a.hits.length,126);
let diff=C.compare(s.a,C.analyze(E.load({...tables,sign:tables.sign.replace('已登记','已撤回')},d.doc.id)));
assert.deepEqual(diff[0].jobs,[3]);assert.equal(diff.length,1);
for(let t of [{...tables,stock:'bad'},{...tables,tests:tables.tests.replace('EV100000','=abs(A1)')},{...tables,ship:tables.ship.replace('在途','在,途')}])assert.throws(()=>E.load(t,d.doc.id));
const mod=structuredClone(d);mod.stock[0].id=mod.stock[1].id;
let k=C.analyze(mod);assert(k.items.slice(0,2).every(x=>x.blocked));
console.log('Seven CSV inputs parsed, unsafe cells rejected and sign-off diff matched')
