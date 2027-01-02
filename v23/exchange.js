/* Explicit CSV boundary. 7 files, no formulas, no guessed locale or time units. */
'use strict';
const Exchange=(()=>{
 const fields={
   tests:'lot part station gauge time source point unit min max value copy report event eventUnit repeat repeatUnit independent cal',
   alarms:'id gauge from to',
   stock:'lot part id seq state qty',ship:'lot part id seq state qty',return:'lot part id seq state qty',repair:'lot part id seq state qty',sign:'lot part id seq state qty'
 };
 const headers=Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v.split(' ')]));
 const norm=x=>{
   const s=String(x??'').trim();if(/[",\r\n]/.test(s)||/^[+=@-]/.test(s)&&!/^[-+]?\d+(\.\d+)?$/.test(s))throw Error('字段含公式或分隔符，请改用 JSON');return s
 };
 function table(d,k){
    const names=headers[k];
    return '\ufeff'+[names.join(','),...(k==='tests'?d.doc.rows:d[k]).map(x=>names.map(i=>norm(x[i])).join(','))].join('\r\n')
 }
 function csv(text,k){
   const lines=text.replace(/^\ufeff/,'').trim().split(/\r?\n/),names=headers[k];
   if(lines.shift()!==names.join(',')||lines.length>100000)throw Error(k+' 表头不符或超过行数上限');
   return lines.map((line,i)=>{
      const cells=line.split(',');if(cells.length!==names.length)throw Error(k+' 第 '+(i+2)+' 行列数错误');
      const x={};
      for(let j=0;j<names.length;j++){
        const col=names[j],s=norm(cells[j]);
        if(['seq','qty','from','to','time'].includes(col)){
           if(col==='time'&&!s){x[col]=null;continue}
           if(!/^\d+$/.test(s)||!Number.isSafeInteger(Number(s)))throw Error(k+' 第 '+(i+2)+' 行整数无效');
           x[col]=Number(s)
        }else if(['cal','independent'].includes(col)){
           if(!/^(true|false)$/i.test(s))throw Error(k+' 第 '+(i+2)+' 行需 true 或 false');
           x[col]=s.toLowerCase()==='true'
        }else if(s||!['repeat','repeatUnit','eventUnit'].includes(col))x[col]=s
      }
      return x
   })
 }
 function load(tables,id){
   if(!id||typeof id!=='string'||!id.trim()||id.length>64||!Object.keys(headers).every(k=>Object.hasOwn(tables,k)))throw Error('工单编号或七表不齐，请按模板文件名一次选中所有 CSV');
   const {tests,...data}=Object.fromEntries(Object.keys(headers).map(k=>[k,csv(tables[k],k)]));
   return {doc:{id,lot:'多批件',part:'多件',station:'多工位',rev:'外部表',product:'七表联合追溯',kind:2,notes:[],rows:tests},...data}
 }
 return {headers,load,table}
})();
if(typeof module!=='undefined')module.exports=Exchange;
