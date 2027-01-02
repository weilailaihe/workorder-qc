'use strict';
function budget23([n,w,a,b,c,s,f,p=100,over=0,train=0,maintenance=0,excel=0]){
 if(![n,w,a,b,c,s,f,p,over,train,maintenance,excel].every(x=>Number.isFinite(x)&&x>=0&&x<=1e6)||p>100||!Number.isInteger(n))throw Error('请核对工单量、非负成本与 0 至 100 的比例');
 const rate=p/100,setup=(f+train)/12,netTime=(a-b)*60*rate-over*(1-rate);
 const contribution=w*netTime/3600-c,top=n*contribution-setup-maintenance+excel;
 const fixed=setup+maintenance+s-excel;
 const burden=rate=>rate&&n&&w?((fixed+n*c)*3600/(n*w)+over*(1-rate))/rate:null;
 return {net:top-s,top,burden:burden(rate),mix:[.1,.2,.5,.8,1].map(x=>[x*100,burden(x)]),quantity:contribution>0?Math.max(0,Math.ceil(fixed/contribution)):null}
}
if(typeof module!=='undefined')module.exports=budget23;
