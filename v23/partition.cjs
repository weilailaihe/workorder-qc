// Property tests for component totals and record state. Does not synthesize evaluation answers.
const Q=require('./engine'),P=require('./infer.cjs'),W=require('./weights.json'),A=require('node:assert/strict');
const base=require('./samples.json')[0];
let n=0;
function check(k,text){
 const order={...base,kind:k,notes:[{...base,seq:9,source:'N',form:'原件',role:['保管员','','检验员'][k],text}]};
 const r=P({order,answer:'齐'});A.equal(r.approved,false);n++;
 return r
}
for(let i=1;i<=96;i++){
 let a=i,b=i*i+2,c=2*i,d=a+b+c;
 const y=i%2?'箱':'托';
 for(let [m,parts] of [[a+b,'两'+y+'分别为'+a+'件和'+b+'件'],[d,'三'+y+'分别为'+a+'件、'+b+'件及'+c+'件']]){
   let msg=u=>parts+'，合计'+u+'件正式件逐件复验全部合格。';
   A.equal(check(2,msg(m)).code[2],'齐');
   for(let x of [m-1,m+1])A.notEqual(check(2,msg(x)).code[2],'齐');
   A.notEqual(check(2,msg(m)+'其中一件不合格。').code[2],'齐')
 }
}
for(let obj of ['隔离台账','隔离登记','隔离记录','封存流水'])for(let state of ['未写入','未保存','提交失败','未成功录入','同步失败','保存失败','上传中断']){
 let x=check(0,'实物在封存区上锁，'+obj+state);
 A.notEqual(x.local[2],'齐');A.notEqual(x.code[2],'齐')
}
for(const sub of ['验证','整改结果','本轮审核意见','验证结论为','验证结果'])for(const verb of ['不通过','未通过','无效','不生效','不予认可']){
 let x=check(1,'质量主管正式签署'+sub+verb+'。');A.notEqual(x.code[2],'齐');A.notEqual(x.local[2],'齐')
}
console.log(n,'partition/record checks')
