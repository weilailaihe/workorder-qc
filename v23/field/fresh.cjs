'use strict';
// New, hand-labelled acceptance contrasts. No previous questions, answers, or API access.
const assert=require('node:assert/strict'),Q=require('./engine'),F=require('./flow'),L=require('./language'),W=require('./weights.json'),lex=require('./lexicon.json'),S=require('./scope'),C=require('./chain'),H=require('./handoff');
function order(part,lot,text,kind=3){
 const ref={part,lot,rev:'J5',station:'精铣乙'};
 return {id:'R-'+part,product:'导向块',kind,...ref,rows:[{...ref,unit:'mm',time:45,gauge:'D71',source:'read-'+part,point:'面2',min:'7.206',max:'7.218',event:'7.211',copy:'7.211',report:'7.211',value:'7.211',independent:true,cal:true}],notes:[{...ref,role:['仓库','质量主管','检验员','客户'][kind],seq:44,source:'cert-'+part,form:'原件',text}]};
}
const score=o=>L.local(S(o,Q.annotate(Q.inspect(o),W),Q),lex);
const tests=[];
for(const [part,other,batch] of [['HX-813','HX-8130','BD771'],['M37','M370','FNY-77'],['C_909','C_908','Z99'],['A/044','A/045','K166']]){
 const grant='客户已书面无条件批准全批让步。';
 const add=(topic,tail,expected,kind=3)=>tests.push({topic,o:order(part,batch,(kind===3?grant:'')+tail,kind),expected});
 for(const t of [part+'除外','但不包含'+part,'但'+part+'不属于授权对象','排除件号 '+part,'仅适用于'+other,'本批不在许可的范围','本件未获准','本次授权中止','许可暂时冻结','授权已暂停生效',batch+'不在批准范围内','本函已撤销','不得用于'+part,'除'+part+'以外均有效','本件不适用'])add('范围或效力',t,'缺');
 for(const t of ['是否包含'+part+'尚待确认','范围附件遗失，批准数量不详','客户正考虑暂停执行','本函明日失效','本件除外，随后补发许可但未核实','本件获批与否存疑'])add('歧义',t,'查');
 for(const t of ['','排除'+other,other+'除外','旧版授权已暂停。现行批复有效','未排除'+part,'本次授权未暂停','明确包含'+part,'另一批暂停执行','本函未过期'])add('正对照',t,'齐');
 for(const t of ['实物逐个放进隔离柜，库房提交登记，写入失败。','本件逐一封存，隔离记录并未落库。'])add('登记失效',t,'缺',0);
 add('登记不明','已逐件隔离，登记是否成功无法核实。','查',0);
 add('重新登记','本件已清点隔离。首次登记失败，后已重新登记成功。','齐',0);
 add('复验差额','整批93件，分为二箱，47件及45件，逐件复验合格。','缺',2);
 add('复验相符','整批93件，分为二箱，47件及46件，逐件复验合格。','齐',2)
}
function semantic(){
 const errors=[],counts={};let tasks=0;
 for(const {topic,o,expected} of tests){
  const r=score(o),n=r.selected;
  const reply=L.online(r,['齐',n.text,'补证'],['1111',n.text]);
  if(r.code[2]!==expected||reply.code[2]!==expected||r.approved||reply.approved)errors.push([o.part,topic,n.text,expected,r.code[2],reply.code[2]]);
  counts[topic]=(counts[topic]||0)+1;
  if(expected!=='齐'&&r.code[2]===expected){
   const book=F.create(o,r);
   if(!book.items.some(x=>x.certificate))continue;
   F.change(book,0,3,'待补证','QA08','审批重核','2027-02-09');
   const copy=F.restore(o,r,JSON.parse(F.packet(o,book)).handoff),csv=F.sheet(copy);
   for(const t of ['QA08','2027-02-09',n.source,'审批重核'])assert.ok(csv.includes(t),t);
   assert.throws(()=>F.change(copy,0,3,'已补证','QA08',n.source,'2027-02-09'));
   assert.equal(copy.approved,false);tasks++;
  }
 }
 console.log(JSON.stringify({counts,total:tests.length,fail:errors.length,obligations:tasks}));
 if(errors.length){console.error(JSON.stringify(errors.slice(0,25)));throw Error('semantic mismatches')}
 assert.equal(tasks,tests.filter(x=>x.expected!=='齐').length)
}
function set(n=6){
 const doc=order('V-05','LA8','客户书面无条件批准全批让步');
 doc.rows=Array.from({length:n},(_,i)=>({...doc.rows[0],lot:i===1?'LB1':'LA8',part:'P'+Math.floor(i/2),source:'u'+i}));
 // keep key unique even across batches
 doc.rows.forEach((r,i)=>{if(i>1)r.part='N'+i});
 return {doc,alarms:[{id:'stop',gauge:'D71',from:30,to:50}],stock:[],ship:[],return:[],repair:[],sign:[]}
}
function lost(){
 const d=set(),s=C.initial(d),id=s.a.items[0].id,ids=s.a.items.map(x=>x.id);
 C.assign(s,ids,3,'QE81','2027-01-31');
 const next=structuredClone(d);next.doc.rows.shift();
 C.revise(s,next);
 assert.ok(s.lastView.rows.some(t=>t.includes('移出待确认')));
 const later=structuredClone(next);later.doc.rows[0].event='7.206';C.revise(s,later);
 const r=C.restore(JSON.parse(C.packet(s))),t=C.tasks(r).find(x=>x.id===id&&x.k===3);
 assert.ok(t&&t.owner==='QE81'&&t.due==='2027-01-31'&&t.scope==='移出待确认');
 assert.ok(C.csv(r).includes('移出待确认')&&C.report(r).includes('移出待确认'));
 assert.throws(()=>C.mark(r,id,3,'close01'));
 assert.throws(()=>C.retire(r,id,'',''));
 C.retire(r,id,'QE81','签发记录-F7');
 const restored=C.restore(JSON.parse(C.packet(r)));
 assert.ok(!C.tasks(restored).some(x=>x.id===id));assert.ok(C.report(restored).includes('签发记录-F7'));
 assert.ok(C.tasks(restored).some(x=>x.part==='P0'&&x.lot==='LB1'));
 C.revise(r,d);assert.equal(C.tasks(r).filter(x=>x.id===id).length,4);
 C.revise(s,d);assert.equal(C.tasks(s).filter(x=>x.id===id).length,4);assert.equal(s.tasks.get(id)[3].owner,'QE81');
 assert.equal(s.approved,false);
 console.log('retention, independent scope, signed removal record, restoration, re-entry OK')
}
module.exports={order,score,set};if(require.main===module){semantic();lost()}
