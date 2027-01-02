const Q=require('./engine.js'),W=require('./weights.json'),path=require('path'),fs=require('fs'),H=process.argv[2]||path.join(__dirname,'../v21/proof/validation');
const read=k=>JSON.parse(fs.readFileSync(path.join(H,k+'.json')));
const prior=read('predictions').details.assist;
const q=read('questions'),gold=read('answers').targets;
const extra=fs.existsSync(path.join(__dirname,'proof/extra.json'))?require('./proof/extra.json').checks:{};
const audit=q.map((o,i)=>{
 const r=Q.annotate(Q.inspect(o),W),rec=prior[i],y=gold[i][2];
 return {y,old:rec.pred[2],direct:rec.claim?.[0]||'查',candidate:Q.arbitrate(r,rec.claim,extra[i]).code[2],requires:!!(r.counter&&rec.claim?.[0]==='齐'),numeric:r.code.slice(0,2).every((v,j)=>v===gold[i][j])}
});
const stat=k=>({correct:audit.filter(a=>a.numeric&&a.y===a[k]).length,risk:audit.filter(a=>a.y!=='齐'&&a[k]==='齐').length,excess:audit.filter(a=>a.y!=='查'&&a[k]==='查').length});
require('node:assert/strict').deepEqual([stat('old').correct,stat('direct').correct,stat('candidate').correct,audit.filter(a=>a.requires).length],[481,495,495,0]);
if(process.argv[3])fs.writeFileSync(process.argv[3],JSON.stringify(q.flatMap((o,i)=>audit[i].requires?[[i,o.kind,prior[i].claim[1]]]:[])));
console.log({old:stat('old'),direct:stat('direct'),guard:stat('candidate'),newCheckNeeded:audit.filter(a=>a.requires).length})
