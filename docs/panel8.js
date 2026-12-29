'use strict';
function source8(){
 const claim=$('claim8').value,gauge=$('gauge8').value;
 const text=$('compare8').value.trim();
 return {claim,gauge,...(text?{reference:text.split(/\n/).map(s=>s.trim().split(/[,，\s]+/))}:{})}
}
function tools8(){
 return '<details><summary>核对工单结论、量具与对照表</summary><label>生产工单<select id="claim8"><option value="unknown">未给结论</option><option value="pass">记录为合格</option><option value="fail">记录为尺寸超差</option></select></label><label>量具校准<select id="gauge8"><option value="unknown">待核查</option><option value="expired">已过期</option><option value="valid">有效</option></select></label><label>第二份记录（可选，每行下限、上限、实测、单位）<textarea rows="2" id="compare8" placeholder="20.005,20.025,20.004,mm"></textarea></label><small>请保持两张表的行序一致。发现冲突先查原件。</small></details>'
}
function compare8(a,p){
 const issues=[],bad=verdict(a).filter(v=>v.code!=='N');
 if(p.claim==='pass'&&bad.length)issues.push('生产工单标为合格，但有 '+bad.length+' 个待核测点');
 if(p.claim==='fail'&&!bad.length)issues.push('工单报超差，检测表未发现异常');
 if(p.gauge==='expired')issues.push('量具已过期，请补测');
 if(p.reference){
  const ref=normalize(p.reference);
  if(ref.length!==a.length)issues.push('两份记录行数不等');
  a.forEach((row,i)=>{if(ref[i]&&row.some((x,j)=>Number(x)!==Number(ref[i][j])))issues.push('第 '+(i+1)+' 行与对照表不一致')});
 }
 return issues
}
function board8(orders){
 const stages=orders.flatMap(o=>o.ai?.events||[]),by=new Map;
 for(const e of stages)for(const t of e.traces||[]){
  let a=by.get(t.model)||[0,0,0];a[0]++;a[1]+=t.tokens;a[2]+=t.yuan;by.set(t.model,a)
 }
 const risk=orders.filter(o=>o.rounds.some(r=>r.checks.some(c=>!c.ok)));
 return '<article><h2>复测风险与调用明细</h2><p>有 '+risk.length+' 张工单曾出现复测触限或区间超限。已复测工单中的占比为 '+(orders.some(o=>o.rounds.length)?(risk.length*100/orders.filter(o=>o.rounds.length).length).toFixed(1)+'%':'暂无')+'。</p>'+(by.size?table(['模型','调用','词元','估算费用 / 元'],[...by].map(([k,a])=>tr([k,a[0],a[1],a[2].toFixed(5)]))):'<small>当前工作区没有关联的真实模型回执。模拟演练不计费。</small>')+'</article>'
}
function archive8(q,all){
 const set=new Set([...q].slice(1).map((_,i)=>q.slice(i,i+2)));
 const ranked=all.map(o=>{
  const text=o.station+' '+o.issue,similar=[...set].filter(t=>text.includes(t)).length;
  const score=similar+5*Number(q.includes(o.station));
  return {o,score}
 }).filter(({score})=>score>0).sort((a,b)=>b.score-a.score);
 return ranked.filter(x=>x.o.state==='已归档').concat(ranked.filter(x=>x.o.state!=='已归档')).slice(0,5).map(x=>x.o)
}
