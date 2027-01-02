const Q=require('./engine.js'),fs=require('node:fs'),path=require('path'),W=JSON.parse(fs.readFileSync(path.join(__dirname,'weights.json')));
const check=x=>{
 const a=performance.now(),r=Q.annotate(Q.inspect(x.order),W),elapsed=performance.now()-a;
 return {ms:elapsed,code:r.code,counter:r.counter,line:r.selected?.i,rank:r.priority.slice(0,5),fused:x.cloud!==undefined?Q.fuse(r,x.cloud,x.ref):null}
};
if(require.main===module)require('readline').createInterface({input:process.stdin}).on('line',s=>console.log(JSON.stringify(check(JSON.parse(s)))));
module.exports=check;