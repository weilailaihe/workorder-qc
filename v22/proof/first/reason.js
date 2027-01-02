/* Four independent factual checks. The business outcome is computed from the signed checklist, never delegated as an approval. */
function reconcile(r,x,ref){
 const n=r.selected,reason=[],out=(status,valid=false)=>({code:[...r.code.slice(0,2),status],valid,quote:valid?x[1]:'',task:valid?x[2]:'回查原件',reason,approved:false});
 const bad=(why,v=false)=>{reason.push(why);return out('查',v)};
 if(!n||!Array.isArray(x)||x.length!==4||typeof x[1]!=='string'||x[1].trim().length<2||!n.text.includes(x[1])||typeof x[2]!=='string'||x[2].length>65||!/^[012]{4}$/.test(x[3])||!['齐','缺','查'].includes(x[0]))return bad('原文定位或四项核对不完整');
 if(r.ambiguous||!n.source||r.notes.filter(a=>a.source===n.source).length!==1)return bad('原件编号、范围或时序不唯一',true);
 if(n.form==='撤回')return out('缺',true);
 if(n.form!=='原件'||(r.kind==='有效性签批'&&n.role!=='质量主管')||(r.kind==='客户让步'&&n.role!=='客户'))return bad('授权或原件属性不足',true);
 const deny=(typeof module!=='undefined'?require('./engine.js'):QC21).clearance(r);if(deny){reason.push(deny.reason);return out(deny.state,true)}
 const checked=x[3].includes('0')?'缺':x[3].includes('2')?'查':'齐';
 if(checked!=='齐')return out(checked,true);
 if(!n.kept.some(a=>a.quote.includes(x[1])||x[1].includes(a.quote)))return bad('引用落在历史或其他对象',true);
 if(r.code[2]!=='齐'||r.counter){
    if(!Array.isArray(ref)||ref.length!==2||ref[0]!=='无反证'||typeof ref[1]!=='string'||ref[1].trim().length<2||!n.text.includes(ref[1])||!n.kept.some(a=>a.quote.includes(ref[1])||ref[1].includes(a.quote)))return bad('反证检查未通过，仍需原件',true)
 }
 return out('齐',true)
}
if(typeof module!=='undefined')module.exports=reconcile;