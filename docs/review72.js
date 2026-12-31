'use strict';
function checkReport72(o,draft){
 show('<h2>对照首检证据核查 8D · v10.6</h2><p>只核对本次草稿。原单、复测和签批状态保持不变。省略单位的小数默认沿用首检表的毫米单位，整数请标注单位。</p>'+
  draft.map((x,i)=>'<label>D'+(i+1)+'<textarea rows="2" maxlength="350" id="seg72'+i+'">'+esc(x)+'</textarea></label>').join('')+
  '<p>仅限获准使用的脱敏数据。发送工位、首检测点和八段文字给所配置的审核模型。最多请求两次，计入本机调用预算。</p><button id="offline81">本机逐段核查 · 无需调用额度</button><button id="audit72" class="hot">同意发送并核查一次</button><div id="out72" aria-live="polite"></div>');
 for(let i=0;i<draft.length;i++)$('seg72'+i).addEventListener('input',()=>{const out=$('out72');if(out.childNodes.length)out.textContent='草稿已更改，请重新核查。'});
 function detail(out,a){
   const title=document.createElement('h3');
   title.textContent=a.disposition+(a.manual?.length?' · 待解释 '+a.manual.map(i=>'D'+i).join('、'):'');
   out.append(title);
   const priority={'矛盾或缺证':0,'人工核查':1,'相符':2};
   const ordered=[...(a.facts||[])].sort((x,y)=>priority[x.verdict]-priority[y.verdict]||x.section-y.section);
   const counts=document.createElement('p');
   counts.textContent='明确风险 '+(a.local?.length||0)+' 段　待解释 '+(a.manual?.length||0)+' 段　仍由主管签认';
   out.append(counts);
   const actions=document.createElement('p');
   let mode='重点';
   for(const view of ['重点','待核','全部']){
     const button=document.createElement('button');
     button.type='button';button.textContent=view==='重点'?'风险与待核':view==='待核'?'只看待核':'全部证据';
     button.onclick=()=>{mode=view;refresh()};
     actions.append(button);
   }
   const records=[];
   function refresh(){
     for(const [d,f] of records)d.hidden=mode==='待核'?f.verdict!=='人工核查':mode==='重点'&&f.verdict==='相符';
     for(const [i,b] of Array.from(actions.children).entries())b.setAttribute('aria-pressed',String(['重点','待核','全部'][i]===mode));
   }
   const note=document.createElement('p');
   note.textContent='点击证据中的“定位原段”核对原句。待核不代表合格，修改草稿后须重新检查。';
   out.append(actions,note);
   if(!ordered.some(f=>f.verdict!=='相符'))mode='全部';
   for(const f of ordered){
     const d=document.createElement('details'),head=document.createElement('summary'),body=document.createElement('p');
     head.textContent=['D'+f.section,f.point,f.field,f.verdict].filter(Boolean).join(' · ');
     body.textContent='原句「'+f.quote+'」　'+f.source+'　'+f.claim+' → '+f.actual;
     if(Number.isFinite(f.readingUm)){
       body.textContent+='。原表实测 '+f.readingUm+' μm，限值 '+f.lowerUm+' 至 '+f.upperUm+' μm';
     }
     if(Number.isFinite(f.deltaUm)&&Number.isFinite(f.measuredUm)&&Number.isFinite(f.boundUm)){
       body.textContent+='。复算 '+f.measuredUm+' − '+f.boundUm+' = '+f.deltaUm+' μm';
     }
     if(f.field==='公差带宽'&&Number.isFinite(f.actualUm)){
       body.textContent+='。上限减下限 '+f.upperUm+' − '+f.lowerUm+' = '+f.actualUm+' μm';
     }
     if(f.scope?.length>1)body.textContent+='。涉及测点 '+f.scope.map(i=>'M'+String(i).padStart(2,'0')).join('、');
     d.open=f.verdict!=='相符';d.append(head,body);
     const jump=document.createElement('button');jump.type='button';jump.textContent='定位原段 D'+f.section;
     jump.onclick=()=>{const box=$('seg72'+(f.section-1));if(!box)return;const i=box.value.indexOf(f.quote);box.focus();if(i>=0&&f.quote)box.setSelectionRange(i,i+f.quote.length)};
     d.append(jump);records.push([d,f]);out.append(d);
   }
   refresh();
 }
 const reasons=a=>Object.entries(a.reasons||{}).map(([n,notes])=>'D'+n+' · '+notes.join('，')).join('。');
 $('audit72').hidden=!online;
 click('offline81',async()=>{
   const fields=draft.map((_,i)=>$('seg72'+i)),button=$('offline81');
   if(fields.some(e=>!e.value.trim()))return warn('请补齐八段文字');
   button.disabled=$('audit72').disabled=true;fields.forEach(e=>e.readOnly=true);
   try{
    const a=await api('audit',{id:o.id,rev:o.rev,draft:fields.map(e=>e.value),localOnly:true});
    $('out72').textContent='本机规则核查 · '+(reasons(a)||'未发现规则覆盖的错误')+'。未调用模型，必须由主管复核。';detail($('out72'),a)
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
     (v.advisory?.length?'保留建议性语句供人核查：'+flag(v.advisory)+'。':'')+(v.retried?'缺项已尝试补查。':'')+'仍需主管复核。'+a.traces.map(t=>t.model+' '+t.tokens+' tokens · ¥'+Number(t.yuan).toFixed(5)).join(' / ');detail(out,v);
  }catch(e){out.textContent=e.message+'。未写入工单。'}
  finally{button.disabled=$('offline81').disabled=false;fields.forEach(e=>e.readOnly=false)}
 });
}
