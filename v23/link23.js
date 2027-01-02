/* Match measurement revisions in a queue before any text reaches a reviewer. */
'use strict';
const EvidenceIndex=(()=>{
 const key=v=>JSON.stringify(v.map(x=>String(x).trim()));
 function make(rows){
    if(!Array.isArray(rows)||rows.length>50000)throw Error('最多导入 50,000 份原件');
    const used=new Map(),groups=new Map(),unknown=[];
    for(const [i,r]of rows.entries()){
       if(!Array.isArray(r)||r.length!==7)throw Error('第 '+(i+1)+' 行应有七个字段');
       if(r.slice(0,5).some(x=>typeof x!=='string'||!x.trim())||typeof r[6]!=='string'||!r[6].trim()||!Number.isSafeInteger(r[5])||r[5]<0){unknown.push(i+1);continue}
       const tag=key(r.slice(1,5)),id=r[0].trim();
       used.set(id,1+(used.get(id)||0));
       if(!groups.has(tag))groups.set(tag,[]);
       groups.get(tag).push(r)
    }
    return function pick(fields){
       if(!Array.isArray(fields)||fields.length<4||fields.slice(0,4).some(x=>typeof x!=='string'||!x.trim()))throw Error('请选择完整对象');
       const matching=groups.get(key(fields.slice(0,4)))||[];
       const max=matching.reduce((v,r)=>Math.max(v,r[5]),-1);
       const top=matching.filter(r=>r[5]===max);
       const why=unknown.length?'原件存在缺字段或序号无效':!top.length?'缺少本件原件':top.length>1?'最新原件同序':used.get(top[0][0].trim())!==1?'原件编号重复':'';
       return {why,hit:why?null:top[0],matching:matching.length,unknown}
    }
 }
 return make
})();
if(typeof module!=='undefined'){
 module.exports=EvidenceIndex;
 if(require.main===module)require('node:readline').createInterface({input:process.stdin}).on('line',s=>{
  const [rows,asks]=JSON.parse(s),lookup=EvidenceIndex(rows);
  console.log(JSON.stringify(asks.map(k=>lookup(k).hit?.[0]??null)))
 })
}