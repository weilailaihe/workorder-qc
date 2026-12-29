'use strict';
function checkReport72(o,draft){
 show('<h2>对照首检证据核查 8D</h2><p>只核对本次草稿。原单、复测和签批状态保持不变。</p>'+
  draft.map((x,i)=>'<label>D'+(i+1)+'<textarea rows="2" maxlength="350" id="seg72'+i+'">'+esc(x)+'</textarea></label>').join('')+
  '<p>仅限获准使用的脱敏数据。发送工位、首检测点和八段文字给所配置的审核模型。最多请求两次，计入本机调用预算。</p><button id="offline81">本机逐段核查 · 无需调用额度</button><button id="audit72" class="hot">同意发送并核查一次</button><div id="out72" aria-live="polite"></div>');
 const reasons=a=>Object.entries(a.reasons||{}).map(([n,notes])=>'D'+n+' · '+notes.join('，')).join('。');
 $('audit72').hidden=!online;
 click('offline81',async()=>{
   const fields=draft.map((_,i)=>$('seg72'+i)),button=$('offline81');
   if(fields.some(e=>!e.value.trim()))return warn('请补齐八段文字');
   button.disabled=$('audit72').disabled=true;fields.forEach(e=>e.readOnly=true);
   try{
    const a=await api('audit',{id:o.id,rev:o.rev,draft:fields.map(e=>e.value),localOnly:true});
    $('out72').textContent='本机规则核查 · '+(reasons(a)||'未发现规则覆盖的错误')+'。未调用模型，必须由主管复核。'
   }catch(e){$('out72').textContent=e.message}
   finally{button.disabled=$('audit72').disabled=false;fields.forEach(e=>e.readOnly=false)}
 });
 click('audit72',async()=>{
  const fields=draft.map((_,i)=>$('seg72'+i)),out=$('out72'),button=$('audit72');
  if(fields.some(e=>!e.value.trim()))return warn('请补齐八段文字');
  button.disabled=$('offline81').disabled=true;fields.forEach(e=>e.readOnly=true);out.textContent='正在对照首检记录…';
  try{
   const a=await api('audit',{id:o.id,rev:o.rev,draft:fields.map(e=>e.value),consent:true});
   const v=a.result,k=v.block;
   if(a.pending){out.textContent='主管复核中断（'+(a.faults.join('、')||'无完整回执')+'）。已保留原单，请检查连接后在此重试。';return}
   const flag=x=>x===null?'无完整回执':x.length?x.map(i=>'D'+i).join('、'):'未标出冲突';
   out.textContent=(k===null?'模型审核未完成，禁止据此判定通过。':'')+(reasons(v)?'本机发现 '+reasons(v)+'。':'')+(a.cached?'取回已完成结果，本次未新增调用。':'')+'版本 '+a.rev+' · 初审 '+flag(v.before)+' · 核对单位和执行凭证后 '+flag(k)+'。'+
     (v.measured===true?'D2 单项读数与原始测点等值。':v.measured===false?'D2 读数或行号与原件不符。':'')+
     (v.advisory?.length?'保留建议性语句供人核查：'+flag(v.advisory)+'。':'')+(v.retried?'缺项已尝试补查。':'')+'仍需主管复核。'+a.traces.map(t=>t.model+' '+t.tokens+' tokens · ¥'+Number(t.yuan).toFixed(5)).join(' / ');
  }catch(e){out.textContent=e.message+'。未写入工单。'}
  finally{button.disabled=$('offline81').disabled=false;fields.forEach(e=>e.readOnly=false)}
 });
}
