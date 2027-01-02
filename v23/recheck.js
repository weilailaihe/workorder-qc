'use strict';
function testReading(trial,pair){
 const chain=typeof module==='undefined'?Chain:require('./field/chain.js');
 const rows=trial.rows.map(([lot,part,gauge,time,source,station,value,unit],i)=>{
   if(pair&&i===trial.k)[value,unit]=pair;
   const [min,max]=unit==='um'?['20005','20025']:['20.005','20.025'];
   return {lot,part,gauge,time,source,station,value,event:value,copy:value,report:value,unit,min,max,point:'外径',independent:true,cal:true}
 });
 const doc={id:'QC-'+trial.j,product:'轴套',lot:'多批',part:'多件',station:'多工位',rev:'V1',kind:2,notes:[],rows};
 const actual=chain.analyze({doc,alarms:trial.alerts,ship:[],stock:[],sign:[],repair:[],return:[]}).items.map(r=>[r.lot,r.part]);
 const obj=rows[trial.k];
 const delta=(xs,ys)=>xs.filter(x=>!ys.some(y=>x[0]===y[0]&&x[1]===y[1]));
 return {count:actual.length,added:delta(actual,trial.truth),removed:delta(trial.truth,actual),obj,approved:false}
}
if(typeof module!=='undefined')module.exports=testReading;
