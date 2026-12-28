'use strict';
const Panel6=(()=>{
const mm=s=>{
 const v=String(s).trim();if(!/^\d{1,4}(\.\d{1,3})?$/.test(v)||Number(v)<=0)throw Error('请填正数，毫米最多三位小数。');
 return Math.round(Number(v)*1000)
};
function calc(rows){
 if(!Array.isArray(rows)||rows.length>12)throw Error('最多 12 个测点');
 return rows.map((r,i)=>{
  if(!Array.isArray(r)||r.length!==3)throw Error('第 '+(i+1)+' 行需包含三个数');
  const [l,h,x]=r.map(mm);if(l>=h)throw Error('第 '+(i+1)+' 行上下限有误');
  return {id:i+1,code:x<l?'L':x>h?'H':x===l||x===h?'B':'N',delta:Math.max(0,l-x,x-h)}
 });
}
function parse(s){
 const a=s.trim().split(/\r?\n/).map(r=>r.trim().split(/\s*[,，]\s*|\s+/).map(x=>(mm(x)/1000).toFixed(3)));
 calc(a);return a
}
function evidence(rows,answers){
 const checks=calc(rows).filter(t=>t.code!=='N');
 if(!checks.length&&rows.length)throw Error('没有需要复测的项目');
 const notes=checks.map(t=>{
  const s=answers[t.id];if(!s||!s.gauge?.trim()||!s.value)throw Error('请补齐第 '+t.id+' 行的量具和读数');
  const [l,h]=rows[t.id-1].map(mm),v=mm(s.value),u=Number(s.uncertainty);
  if(!Number.isInteger(u)||u<=0||u>1000)throw Error('请填写正整数微米的不确定度');
  return {id:t.id,gauge:s.gauge.trim(),value:(v/1000).toFixed(3),uncertainty:u,pass:v-u>l&&v+u<h};
 });
 if(!checks.length&&!answers.note?.trim())throw Error('缺少复查记录');
 return {checks:notes,note:answers.note||'',pass:notes.length>0&&notes.every(x=>x.pass)}
}
function find(text,docs){
 const tokens=s=>{
  const a=(s.toLowerCase().match(/[a-z0-9]+|[\u4e00-\u9fa5]/g)||[]);return new Set(a.concat(a.slice(1).map((c,i)=>a[i]+c)))
 };
 const q=tokens(text),sets=docs.map(d=>tokens(d.key)),counts=new Map();
 sets.forEach(s=>s.forEach(w=>counts.set(w,(counts.get(w)||0)+1)));
 const w=t=>(t.length>1?2:.45)*Math.log((docs.length+1)/(1+(counts.get(t)||0)));
 return sets.map((s,i)=>({item:docs[i],score:[...s].reduce((n,t)=>n+(q.has(t)?w(t)**2:0),0)/Math.max(1,Math.sqrt([...s].reduce((n,t)=>n+w(t)**2,0)))})).filter(t=>t.score>1.15).sort((a,b)=>b.score-a.score).slice(0,3).map(t=>t.item);
}
function audit(rows,result){
 if(!result||!Array.isArray(result.tests)||result.draft?.length!==8||!result.draft.every(x=>typeof x==='string'&&x.trim()))return false;
 const v=calc(rows),ids=v.filter(x=>x.code!=='N').map(x=>x.id);
 if(result.codes?.length!==rows.length||result.delta?.length!==rows.length||result.tests.length!==ids.length)return false;
 return v.every((x,j)=>result.codes[j]===x.code&&result.delta[j]===x.delta)&&ids.every(i=>result.tests.filter(a=>a[0]===i&&a[1]&&a[2]).length===1);
}
return {mm,parse,calc,find,evidence,audit}
})();
if(typeof module!=='undefined')module.exports=Panel6;
