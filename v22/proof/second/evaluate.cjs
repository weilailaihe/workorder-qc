'use strict';
const fs=require('node:fs'),path=require('node:path'),Q=require('./engine.js'),W=require('./weights.json');
function evaluate(previous,dir){
 const A=require(path.resolve(previous,'engine.js')),read=f=>JSON.parse(fs.readFileSync(path.join(dir,f+'.json')));
 const data=read('raw').records;
 return read('questions').map((o,i)=>{
  const {claim,ref,review}=data[i],old=A.annotate(A.inspect(o),W),a=Q.annotate(Q.inspect(o),W),reply=Q.arbitrate(a,claim,review);
  return {previous:old.code[2],fusion:A.fuse(old,claim,ref).code[2],direct:claim[0],local:a.code[2],guard:reply.code[2],reason:reply.reason[0]}
 })
}
if(require.main===module)fs.writeFileSync(path.join(process.argv[3],'predictions.json'),JSON.stringify(evaluate(process.argv[2],process.argv[3])));
module.exports=evaluate;
