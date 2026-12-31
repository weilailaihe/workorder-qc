'use strict';
// Collect requests, never observations of approval. This runs entirely in the page.
function evidenceTasks(a){
 const groups=new Map();
 const routes={
  measure:['检验员','原始测量记录','核对点号、单位、上下限和实测值。重值须注明点号，接近界限须附判定阈值。'],
  scope:['质量主管','批次与客户凭证','核对批次、抽样范围或客户回执，首件记录不能替代。'],
  contain:['现场负责人','隔离与处置记录','说明拟采取还是已经执行。已执行须附处置单、时间和责任人。'],
  root:['工艺工程师','根因验证','区分待查假设与已验证原因。定论须附调查记录、验证方法和结果。'],
  change:['工艺工程师','整改执行记录','核对变更前后参数、版本、执行时间及验证结果。'],
  repeat:['检验员','独立复测记录','补充原点号、量具编号、复测值和时间。不要复用首检读数。'],
  release:['质量主管','审批与放行依据','核对审批人、签认时间及适用范围，未获授权时保持待审。'],
  human:['质量主管','复核模型异议','逐段核对原文和独立证据，保留模型异议供主管审阅。'],
  plan:['质量主管','人员与任务记录','核查分工、责任人与任务状态。']
 };
 function add(key,n,status,quote,why,point){
   if(!groups.has(key)){
     const [owner,kind,next]=routes[key];groups.set(key,{key,owner,kind,next,lines:[],sections:[],risk:false});
   }
   const item=groups.get(key);
   if(!item.sections.includes(n))item.sections.push(n);
   if(status!=='人工核查')item.risk=true;
   const desc=['D'+n,point,status,quote?'「'+quote+'」':'',why].filter(Boolean).join(' · ');
   if(!item.lines.includes(desc))item.lines.push(desc);
 }
 for(const f of a.facts||[]){
   if(f.verdict==='相符')continue;
   const n=f.section,k=f.field,why=f.actual||'';
   let key=({1:'plan',2:'measure',3:'contain',4:'root',5:'change',6:'repeat',7:'change',8:'release'})[n];
   if(/批次|客诉/.test(k)||/抽检|批量|客户回执|批次/.test(why))key='scope';
   else if(/放行|签认|审批|授权|关闭/.test(why)&&k!=='复测凭证')key='release';
   else if(k==='复测凭证'||/复测明细|复测值/.test(why))key='repeat';
   else if(f.point||f.scope?.length||/测点|阈值|单位|读数|数值|限值/.test(why)||/实测|限|计数|测点|公差|阈值|区间/.test(k))key='measure';
   add(key,n,f.verdict,f.quote,why,f.point);
 }
 for(const n of a.before||[])add('human',n,'模型异议','','须结合本段原文核实');
 return [...groups.values()].sort((a,b)=>Number(b.risk)-Number(a.risk)||a.sections[0]-b.sections[0]);
}
function handoffText(tasks,label){
 const lines=['工单智检 · 核查清单',label,'仅列出需补充的依据，不代表已派单、已执行或批准放行。'];
 for(const [i,t] of tasks.entries()){
   lines.push('',(i+1)+'. '+t.owner+' / '+t.kind,t.next,...t.lines.map(x=>'  '+x));
 }
 return lines.join('\n');
}
function downloadTasks(tasks,label){
 const file=new Blob(['\ufeff',handoffText(tasks,label)],{type:'text/plain;charset=utf-8'});
 const url=URL.createObjectURL(file),a=document.createElement('a');
 a.href=url;a.download='工单智检-补证清单.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
// End shared task helpers

function checkReport72(o,draft){
 show('<h2>对照首检证据核查 8D · v10.6.1</h2><p>只核对本次草稿。原单、复测和签批状态保持不变。省略单位的小数默认沿用首检表的毫米单位，整数请标注单位。</p>'+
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
   const tasks=evidenceTasks(a);
   if(tasks.length){
     const h=document.createElement('h3');h.textContent='补证清单 · '+tasks.length+' 类资料';out.append(h);
     const tip=document.createElement('p');tip.textContent='按建议责任人整理，仅在本机生成。文件含原句和读数，请按企业要求保管。';out.append(tip);
     for(const task of tasks){
       const panel=document.createElement('details'),head=document.createElement('summary'),next=document.createElement('p');
       head.textContent=task.owner+' · '+task.kind+'　'+task.sections.map(n=>'D'+n).join('、');
       next.textContent=task.next;panel.append(head,next);
       for(const line of task.lines){
         const p=document.createElement('p');p.textContent=line;panel.append(p);
       }
       out.append(panel);
     }
     const save=document.createElement('button');save.type='button';save.textContent='下载本版补证清单';
     save.onclick=()=>downloadTasks(tasks,'工单 '+o.id+' · 版本 '+o.rev+' · '+(a.localOnly?'本机核查':'联合核查'));
     out.append(save);
   }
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
   $('out72').textContent='正在重新核对本版草稿…';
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
