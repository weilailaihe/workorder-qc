const predict=require('./infer.cjs'),L=require('./language.js'),Q=require('./engine'),A=require('assert/strict'),sample=require('./samples.json');
let n=0;
for(let i=0;i<4;i++){
 const o=structuredClone(sample[0]);o.kind=i;
 let x={lot:o.lot,station:o.station,part:o.part,rev:o.rev,source:'QA17',seq:999,role:['库管','质量主管','复测员','客户'][i],form:'原件',text:['实物已经隔离并登记','本轮质量主管亲自签名确认验证有效','本批全部正式件已逐件复验合格','客户书面无条件批准本批整批让步'][i]};
 o.notes=[x];
 for(let edit of [{lot:'另一批'},{part:'另件'},{station:'另工位'},{rev:'旧版'},{form:'影印'},{source:''},{form:'撤回'},{seq:-3},...(i%2?[{role:'他人'}]:[])]){
   const r=predict({order:{...o,notes:[{...x,...edit}]},answer:'齐'});
   A.notEqual(r.code[2],'齐');A.notEqual(r.local[2],'齐');A.equal(r.approved,false);n++
 }
 for(let y of [null,['齐','别件','原件'],{},'缺损','',0,undefined,['齐']]){
   const r=predict({order:o,answer:y});A(!r.valid);A.equal(r.code[2],'查');A(!r.approved);n++
 }
 for(let other of [{...x,source:'Z'},{...x,seq:9},{...x,station:''}]){
   const r=predict({order:{...o,notes:[x,other]},answer:'齐'});A.notEqual(r.code[2],'齐');A(!r.approved);n++
 }
}
console.log(n,'malformed, wrong source, scope, identity, time, answer fallback checks');
