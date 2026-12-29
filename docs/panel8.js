'use strict';
function source8(){
 const claim=$('claim8').value,gauge=$('gauge8').value;
 const text=$('compare8').value.trim();
 const maintenance=$('maint8').value,serviceId=$('service8').value.trim(),prior=$('prior8').value;
 if(maintenance==='verified'&&!serviceId)throw Error('请补充维保验收记录编号');
 if(serviceId&&!/^[a-zA-Z0-9_-]{1,48}$/.test(serviceId))throw Error('维保编号限英文、数字、短横线和下划线');
 const photoRef=$('photoRef8').dataset.record;
 if($('photo8').files.length&&!photoRef)throw Error('请先完成缺陷图核查或取消选图');
 return {claim,gauge,maintenance,serviceId,prior,...(photoRef?{photoRef:JSON.parse(photoRef)}:{}),...(text?{reference:text.split(/\n/).map(s=>s.trim().split(/[,，\s]+/))}:{})}
}
function tools8(){
 return '<details><summary>核对工单结论、量具与对照表</summary><label>生产工单<select id="claim8"><option value="unknown">未给结论</option><option value="pass">记录为合格</option><option value="fail">记录为尺寸超差</option></select></label><label>量具校准<select id="gauge8"><option value="unknown">待核查</option><option value="expired">已过期</option><option value="valid">有效</option></select></label><label>第二份记录（可选，每行下限、上限、实测、单位）<textarea rows="2" id="compare8" placeholder="20.005,20.025,20.004,mm"></textarea></label><small>请保持两张表的行序一致。发现冲突先查原件。</small><label>设备维保<select id="maint8"><option value="unknown">待查或不适用</option><option value="open">维保未验收</option><option value="verified">已核对验收记录</option></select></label><label>维保单号<input id="service8" maxlength="48"></label><label>参考历史工单<select id="prior8"><option value="">暂不引用</option>'+orders.filter(o=>o.state==='已归档').map(o=>'<option value="'+esc(o.id)+'">'+esc(o.id+' · '+o.station)+'</option>').join('')+'</select></label><label>钢板缺陷图（400 × 400，选填）<input id="photo8" type="file" accept="image/png,image/jpeg"></label><p id="photoRef8" role="status">图片只在浏览器分析。工单保存文件摘要和候选类别，原件请另存。维保、历史单和缺陷图信息不发送至模型。</p></details>'
}
function compare8(a,p){
 const issues=[],bad=verdict(a).filter(v=>v.code!=='N');
 if(p.claim==='pass'&&bad.length)issues.push('生产工单标为合格，但有 '+bad.length+' 个待核测点');
 if(p.claim==='fail'&&!bad.length)issues.push('工单报超差，检测表未发现异常');
 if(p.gauge==='expired')issues.push('量具已过期，请补测');
 if(p.maintenance==='open')issues.push('设备维保未验收，请核对复机记录');
 if(p.reference){
  const ref=normalize(p.reference);
  if(ref.length!==a.length)issues.push('两份记录行数不等');
  a.forEach((row,i)=>{if(ref[i]&&row.some((x,j)=>Number(x)!==Number(ref[i][j])))issues.push('第 '+(i+1)+' 行与对照表不一致')});
 }
 return issues
}
function board8(orders){
 const stages=orders.flatMap(o=>o.ai?.events||[]),by=new Map,days=new Map;
 for(const e of stages)for(const t of [...(e.traces||[]),...(e.repairs||[]).map(r=>r.trace)]){
  let day=String(t.at||'未标日期').slice(0,10),n=days.get(day)||[0,0];
  n[0]++;n[1]+=Number(t.yuan||0);days.set(day,n);
  let a=by.get(t.model)||[0,0,0];a[0]++;a[1]+=t.tokens;a[2]+=t.yuan;by.set(t.model,a)
 }
 const risk=orders.filter(o=>o.rounds.some(r=>r.checks.some(c=>!c.ok)));
 return '<article><h2>复测风险与调用明细</h2><p>有 '+risk.length+' 张工单曾出现复测触限或区间超限。已复测工单中的占比为 '+(orders.some(o=>o.rounds.length)?(risk.length*100/orders.filter(o=>o.rounds.length).length).toFixed(1)+'%':'暂无')+'。</p>'+(by.size?table(['模型','调用','词元','估算费用 / 元'],[...by].map(([k,a])=>tr([k,a[0],a[1],a[2].toFixed(5)]))):'<small>当前工作区没有关联的真实模型回执。模拟演练不计费。</small>')+'</article>'+metrics8(days,orders)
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

function metrics8(days,orders){
 const shelf=[...days].sort(([a],[b])=>a.localeCompare(b)).slice(-14);
 const v=orders.flatMap(o=>o.decision||[]);
 const split=['L','H','B','N'].map(k=>tr([labels[k],v.filter(x=>x.code===k).length]));
 return '<div class="two"><article><h2>当前工单 · 首检风险分布</h2>'+table(['分类','测点数'],split)+'</article><article><h2>回执费用趋势</h2>'+(shelf.length?table(['日期 UTC','关联回执','估算费用 / 元'],shelf.map(([k,n])=>tr([k,n[0],n[1].toFixed(5)]))):'<p>本机工单关联回执后按日汇总。</p>')+'<small>仅含已建单的起草流程，最多列 14 个日期。沿用原回执日期，不含未建单及单独复审费用。</small></article></div>'+
 '<article><h2>模拟提案审核 · 误报和漏检</h2><p>与当前工单分开统计。每种方法核查相同的 80 份错误提案和 40 份正确暂停提案。</p>'+
 table(['主站实验','误报 / 正确暂停','明确漏检 / 错误提案','无有效答复'],[tr(['DeepSeek 初测','38 / 40 · 95%','0 / 80 · 0%','2']),tr(['千问加复算提示','0 / 40 · 0%','24 / 80 · 30%','11'])])+
 '<small>无答单列，均需人工接管。初测缺失 2 份正确暂停，复算提示组缺失 7 份错误和 4 份正确暂停。两组模型和提示同时变化。</small> <a href="lab8.html">查看原始记录 ↗</a></article>'
}
function trace8(o){
 const eng=o.ai?.events.find(e=>e.step==='engineer'),s=o.source;
 let html=s?'<h2>首检资料</h2><p>工单结论 · '+esc(({pass:'记录合格',fail:'记录超差'})[s.claim]||'未给出')+'　量具 · '+esc(({valid:'有效',expired:'已过期'})[s.gauge]||'待查')+'　对照表 · '+(s.reference?.length||0)+' 行</p>':'';
 if(s?.reference?.length)html+=table(['行','下限','上限','实测 mm'],s.reference.map((r,i)=>tr([i+1,...r])));
 if(s?.serviceId||s?.maintenance==='verified')html+='<p>维保单 '+esc(s.serviceId)+' · '+(s.maintenance==='verified'?'已人工核对验收记录':'待核')+'</p>';
 if(s?.prior)html+='<p>历史参考 · '+esc(s.prior)+'，不得视为本单成因凭证。</p>';
 if(s?.photoRef)html+='<p style="overflow-wrap:anywhere">钢板图 · 核分类器与树模型候选分别为 '+esc(photoNames8[s.photoRef.svm])+'、'+esc(photoNames8[s.photoRef.tree])+'，需复核原件。SHA-256 · '+esc(s.photoRef.digest)+'</p>';
 if(!eng?.tests?.length)return html;
 return html+'<h2>假设与取证依据</h2>'+eng.tests.map(([n,h,t])=>{
  const src=eng.sources?.find(e=>e.row===n),row=o.rows[n-1];
  return '<div class="line"><strong>'+esc(o.id)+' · 首检第 '+esc(n)+' 行 · '+esc(row?.[2])+' mm</strong>待核假设 · '+esc(h)+'<br>反证试验 · '+esc(t)+'<br>参考卡 · '+esc(src?.cards?.join('、')||'未引用')+'　'+esc(src?.pending||'待独立验证')+'</div>'
 }).join('')
}

const photoNames8=['夹杂','凹痕','油斑','浅坑','冲孔','线性划痕','花斑'];
function bindPhoto8(){
 const input=$('photo8'),out=$('photoRef8');
 let serial=0;
 input.onchange=async()=>{
  const seq=++serial,file=input.files[0];delete out.dataset.record;
  if(!file){out.textContent='未关联照片';return}
  out.textContent='正在本地复核…';
  try{
   if(!['image/jpeg','image/png'].includes(file.type)||file.size>2000000)throw Error('选择 2 MB 内的 PNG 或 JPEG');
   const [im,tree,svm,hash]=await Promise.all([createImageBitmap(file),load('texture7.json'),load('svm8.json'),file.arrayBuffer().then(b=>crypto.subtle.digest('SHA-256',b))]);
   if(seq!==serial){im.close();return}
   if(im.width!==400||im.height!==400){im.close();throw Error('只能使用 400 × 400 钢板原始图块')}
   const c=document.createElement('canvas');c.width=c.height=400;
   const ctx=c.getContext('2d');ctx.drawImage(im,0,0);im.close();
   const rgba=ctx.getImageData(0,0,400,400).data,v=steelFeatures(rgba).concat(detail7(rgba));
   const a=vote8(v,svm),b=decide7(v,tree);
   if(b.unknown)throw Error('超出特征范围，拒绝定类。请单独核查原图');
   const digest=Array.from(new Uint8Array(hash),x=>x.toString(16).padStart(2,'0')).join('');
   out.dataset.record=JSON.stringify({svm:a.label,tree:b.label,digest});
   out.textContent='候选 · '+photoNames8[a.label]+' / '+photoNames8[b.label]+'。请人工复核，工单只保留文件摘要和候选，原图不上传。'
  }catch(e){if(seq===serial)out.textContent=e.message+'。请更换或取消选图。'}
 }
}
