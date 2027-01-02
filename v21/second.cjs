const Q=require('./engine.js'),R=require('./reason.js'),W=require('./weights.json');
require('readline').createInterface({input:process.stdin}).on('line',s=>{
 const {order,cloud,ref}=JSON.parse(s),r=Q.annotate(Q.inspect(order),W);
 console.log(JSON.stringify(R(r,cloud,ref)))
});