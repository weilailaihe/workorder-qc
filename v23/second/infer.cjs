'use strict';
const Q=require('./engine'),scope=require('./scope'),L=require('./language'),W=require('./weights.json'),ML=require('./lexicon.json');
function predict({order:o,answer,review}){
 const start=performance.now(),r=L.local(scope(o,Q.annotate(Q.inspect(o),W),Q),ML);
 const n=r.selected;
 const claim=typeof answer==='string'?[answer,n?.text,Q.want[o.kind]]:answer;
 const a=L.online(r,claim,null),optional=review?L.online(r,claim,review):a;
 return {line:n?.i,local:r.code,raw:r.learning?.pred,score:r.learning?.score,reason:r.localReason,counter:r.counter,forced:!!Q.clearance(r),code:a.code,optional:optional.code,valid:a.valid,approved:a.approved,ms:performance.now()-start,hits:r.trace.gaugeRows,unknown:r.trace.unknownRows,parts:r.trace.affectedParts,batches:r.batches}
}
if(require.main===module)require('readline').createInterface({input:process.stdin}).on('line',s=>console.log(JSON.stringify(predict(JSON.parse(s)))));
module.exports=predict;
