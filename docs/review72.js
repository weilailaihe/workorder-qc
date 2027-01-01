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
   if(f.verdict==='相符'||f.verdict==='语义已识别')continue;
   const n=f.section,k=f.field,why=f.actual||'';
   let key=({1:'plan',2:'measure',3:'contain',4:'root',5:'change',6:'repeat',7:'change',8:'release'})[n];
   if(/批次|客诉/.test(k)||/抽检|批量|客户回执|批次/.test(why))key='scope';
   else if(/放行|签认|审批|授权|关闭/.test(why)&&k!=='复测凭证')key='release';
   else if(k==='复测凭证'||/复测明细|复测值/.test(why))key='repeat';
   else if(/定性阈值|测点与范围|跨段核对|对应记录/.test(k))key='measure';
   else if(f.point||(f.scope?.length&&f.source==='首检原表')||/测点|阈值|单位|读数|数值|限值/.test(why)||/实测|限|计数|测点|公差|阈值|区间/.test(k))key='measure';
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

function transcriptPanel16(order) {
 const panel=document.createElement('details');
 panel.className='tr16';
 panel.innerHTML='<summary>与独立抄件核对 · 赛事模型</summary><p>从另一份已脱敏的首检记录复制文本，每行一个测点。填入点号、单位、公称值、下偏差、上偏差和本次实测，允许调整列序。请勿复制姓名、批号和客户信息。</p>'+
 '<label>测量抄件<textarea rows="4" maxlength="2500" placeholder="M01 mm 公称20.015 下偏差-0.010 上偏差+0.010 本次实测20.004"></textarea></label>'+
 '<label><input type="checkbox" style="width:auto"> 已确认来源独立并完成脱敏，同意仅发送上方抄件至 OpenCSG 赛事模型。本次请求计入本机预算。</label>'+
 '<p><button type="button" disabled>抄录与核对</button></p><div aria-live="polite"></div>';
 const lines=panel.querySelector('textarea'),agree=panel.querySelector('input'),check=panel.querySelector('button'),report=panel.lastElementChild;
 const reset=()=>{check.disabled=!(agree.checked&&lines.value.trim().length)};
 lines.oninput=()=>{agree.checked=false;reset();report.replaceChildren()};
 agree.onchange=reset;
 check.onclick=async()=>{
   if(!agree.checked||check.disabled)return;
   check.disabled=agree.disabled=lines.readOnly=true;
   report.textContent='正在核实抄件。工单原件保留在本机…';
   try{
      const z=await api('audit',{purpose:'transcript',id:order.id,rev:order.rev,contest:true,consent:true,lines:lines.value});
      if(!panel.isConnected)return;
      const r=z.result;
      if(!r?.transcript||z.rev!==order.rev||!r.needsHuman||r.release!==false)throw Error('本次结果与原始版本不符');
      const meta=z.traces[0],label={内:'严格限内',外:'越限',边:'触限',缺:'缺测'};
      const h=document.createElement('strong');
      h.textContent='与原件不符 '+r.conflicts.length+' 点，模型与复算分歧 '+r.modelDisputes.length+' 点。';
      report.replaceChildren(h);
      const note=document.createElement('p');
      note.textContent=(z.cached?'复用已存结果，本次无新调用':meta.model+' · '+meta.tokens+' tokens · 约 ¥'+meta.yuan)+'。数值统一为微米。判定分歧或抄件不符请调取原件，仍需主管签认。';
      report.append(note);
      for(const item of r.items){
        const region=document.createElement('div');
        region.className='audit16row'+(!item.match||item.dispute||item.retest?' inspect16':'');
        const title=document.createElement('strong');title.textContent=item.point+'　'+(item.match?'与原件相符':'抄件与工单不符')+(item.retest?' · 隔离复测':'');
        const p=document.createElement('div');p.textContent='原件 '+item.original[2]+'（'+item.original[0]+' 至 '+item.original[1]+'） · '+item.originState;
        const q=document.createElement('div');q.textContent='抄件 '+(item.actual??'缺测')+'（'+item.low+' 至 '+item.high+'） · 模型判为'+label[item.direct]+'，复算为'+label[item.program];
        region.append(title,p,q);report.append(region);
      }
   }catch(e){report.textContent=e.message+'。核对未完成，工单保持原状。'}
   finally{agree.disabled=lines.readOnly=agree.checked=false;reset()}
 };
 $('dialogBody').querySelector('h2').after(panel);
}
function checkReport72(o,draft){
 show('<h2>对照首检证据核查 8D · v16.0</h2><p>只核对本次草稿。原单、复测和签批状态保持不变。省略单位的小数默认沿用首检表的毫米单位，整数请标注单位。</p>'+
  draft.map((x,i)=>'<label>D'+(i+1)+'<textarea rows="2" maxlength="350" id="seg72'+i+'">'+esc(x)+'</textarea></label>').join('')+
  '<p>本机核查先复算原表，遇到待核的测量关系、动作或凭证时，在本机分开核查，可追加 D2 疑点，或将有分歧的间接推断转为待核。主管核实前不可据此放行。不会上传工单。若另行启用联网审核，需授权发送脱敏数据并计入调用预算。</p><label style="display:flex;align-items:center;gap:.55rem;margin-bottom:.8rem"><input type="checkbox" id="renew14" style="width:auto">重新推理，不复用 5 分钟内相同版本的本机结果</label><button id="brief16" class="hot">八段初筛 · 不调用模型</button><button id="quick14">查看原表算式</button><button id="quickAI14" class="hot">AI 凭证速查</button><button id="offline81">完整核查 · 按需启用本机模型</button><button id="focus16" class="hot">本机分段核证</button><label hidden id="privacy16"><input type="checkbox" id="agree16" style="width:auto">已脱敏，同意本次将首检数值和未核实段落发送至 OpenCSG 赛事专用模型，按量计费。请先核实券额和有效期。</label><button id="audit72" class="hot">同意发送并核查一次</button><div id="readings14" aria-live="polite"></div><div id="signals14" aria-live="polite"></div><div id="out72" aria-live="polite"></div>');
 if(online&&contestMode)transcriptPanel16(o);
 for(let i=0;i<draft.length;i++)$('seg72'+i).addEventListener('input',()=>{const out=$('out72');$('readings14').replaceChildren();$('signals14').replaceChildren();if(out.childNodes.length)out.textContent='草稿已更改，请重新核查。'});
 function detail(out,a){
   const title=document.createElement('h3');
   title.textContent=a.disposition+(a.manual?.length?' · 待解释 '+a.manual.map(i=>'D'+i).join('、'):'');
   out.append(title);
   const priority={'矛盾或缺证':0,'人工核查':1,'语义已识别':2,'相符':3};
   const alert=f=>f.verdict==='人工核查'||f.verdict==='矛盾或缺证';
   const resolved=(a.facts||[]).filter(f=>f.semantic&&!alert(f));
   if(resolved.length){
     const tip=document.createElement('p');
     tip.textContent='语境复核 '+resolved.length+' 条 · 在全部证据中查看。识别到计划或建议，不代表已执行。';
     out.append(tip);
   }
   const seq=a.v14?.suggestedOrder||[];
   const rank=f=>f.verdict==='人工核查'&&seq.includes(f.section)?seq.indexOf(f.section):10;
   const ordered=[...(a.facts||[])].sort((x,y)=>priority[x.verdict]-priority[y.verdict]||rank(x)-rank(y)||x.section-y.section);
   if(seq.length>1){
     const tip=document.createElement('p');
     tip.textContent='建议先核对 '+seq.map(n=>'D'+n).join(' → ')+'。短句分类器只调整查阅次序，不修改判定。';out.append(tip);
   }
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
     for(const [d,f] of records)d.hidden=mode==='待核'?f.verdict!=='人工核查':mode==='重点'&&!alert(f);
     for(const [i,b] of Array.from(actions.children).entries())b.setAttribute('aria-pressed',String(['重点','待核','全部'][i]===mode));
   }
   const note=document.createElement('p');
   note.textContent='点击证据中的“定位原段”核对原句。待核不代表合格，修改草稿后须重新检查。';
   out.append(actions,note);
   if(!ordered.some(alert))mode='全部';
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
     if(f.prior){
       const audit=document.createElement('span');
       audit.style.display='block';
       audit.textContent='复核前 · '+f.prior.field+' · '+f.prior.verdict+'　'+f.prior.actual;
       body.append(audit);
     }
     if(f.inherited)body.textContent+='。上文「'+f.inherited+'」';
     d.open=alert(f);d.append(head,body);
     const jump=document.createElement('button');jump.type='button';jump.textContent='定位原段 D'+f.section;
     jump.onclick=()=>{const box=$('seg72'+(f.section-1));if(!box)return;const i=box.value.indexOf(f.quote);box.focus();if(i>=0&&f.quote)box.setSelectionRange(i,i+f.quote.length)};
     d.append(jump);records.push([d,f]);out.append(d);
   }
   refresh();
 }
 const reasons=a=>Object.entries(a.reasons||{}).map(([n,notes])=>'D'+n+' · '+notes.join('，')).join('。');
 $('audit72').hidden=!online;
 $('privacy16').hidden=!(online&&contestMode);
 if(contestMode)$('audit72').textContent='赛事核证 · 单次发送';
 for(const [i] of draft.entries())$('seg72'+i).addEventListener('input',()=>{
   $('agree16').checked=false;
   $('out72').replaceChildren();
   $('signals14').replaceChildren();
   $('readings14').replaceChildren();
 });
 const preview=$('quick14'),premise=$('readings14');
 function displayLedger(info){
   if(!['measurements','evidencePreview'].includes(info.phase)||info.rev!==o.rev||!info.needsHuman)throw Error('原表预检不可用，请重新载入工单');
   const nodes=info.checks,critical=nodes.filter(x=>x.retest);
   premise.replaceChildren();
   const head=document.createElement('strong');
   head.textContent='首检复算 · 版本 '+info.rev+'　'+nodes.length+' 项中 '+critical.length+' 项需隔离复测';
   const hint=document.createElement('p');
   hint.textContent='仅按保存的原表核算。触限和越限分开列出，结果不含 8D 语义判断，须由主管复核。';
   const wrap=document.createElement('div'),table=document.createElement('table');
   wrap.style.overflowX='auto';table.style.cssText='min-width:620px;width:100%;border-collapse:collapse;text-align:left';
   const row=(cells,tag,color)=>{const tr=document.createElement('tr');tr.style.backgroundColor=color;
     for(const s of cells){const td=document.createElement(tag);td.style.cssText='padding:8px;border-bottom:1px solid #e8dcda;white-space:nowrap';td.textContent=s;tr.append(td)}table.append(tr)};
   row(['点号','上下限 mm','实测 mm','判定','原表依据','处理'],'th','#f3f3f3');
   for(const x of [...critical,...nodes.filter(x=>!x.retest)])row([x.key,x.minimum+' – '+x.maximum,x.reading,x.state,x.explanation,x.retest?'隔离复测':'主管核对'],'td',x.retest?(x.gap?'#ffeded':'#fff6e2'):'#fff');
   wrap.append(table);premise.append(head,wrap,hint);
   if(info.phase==='evidencePreview'){
     if(info.complete!==false)throw Error('预检状态不正确');
     const card=document.createElement('section');
     card.style.cssText='border:1px solid #ead9d7;border-top:3px solid #9d252e;margin:14px 0;padding:14px;background:white;color:#2a2626';
     const add=(tag,txt)=>{const el=document.createElement(tag);el.textContent=txt;card.append(el);return el};
     const scoped=info.conditions||[];
     const bad=[...info.assertions,...scoped].filter(x=>!x.match).length;
     add('strong','草稿预检　'+(info.assertions.length+scoped.length)+' 项关系核对 · '+bad+' 项冲突 · '+info.leads.length+' 条凭证线索');
     add('p','仅检查能明确解析的陈述，未完成模型审核。没有提示也须核对原件。').style.color='#645d5e';
     const line=(n,q,v,alert)=>{
       const item=add('div','');item.style.cssText='border-top:1px solid #efe7e5;padding:9px 0;overflow-wrap:anywhere';
       const signal=document.createElement('strong');signal.textContent='D'+n+'　'+v;signal.style.color=alert?'#982133':'#315851';item.append(signal);
       const text=document.createElement('div');text.textContent=q;item.append(text);
       const btn=document.createElement('button');btn.type='button';btn.textContent='查看 D'+n+' 原文';
       btn.onclick=()=>{const box=$('seg72'+(n-1));box.focus();const k=box.value.indexOf(q);if(k>=0)box.setSelectionRange(k,k+q.length)};
       item.append(btn);
     };
     for(const x of info.assertions.slice().sort((x,y)=>Number(x.match)-Number(y.match))){
       const ref=[...new Set(x.rows)].map(k=>'M'+String(k).padStart(2,'0')).join('、');
       line(2,x.phrase,(x.match?'相符':'冲突')+' · '+ref+' · '+x.operation+'　草稿 '+x.expected+x.unit+' / 原表 '+x.actual+x.unit,!x.match);
     }
     for(const x of scoped)line(x.section,x.quote,(x.match?'已核对':'需核实')+(x.complete?'':'（部分陈述）')+' · '+x.reason,!x.match);
     for(const x of info.leads)line(x.section,x.quote,'待补证 · '+x.why,true);
     if(!info.assertions.length&&!scoped.some(x=>x.section===2))add('p','D2 暂无可直接核对的算式。请运行完整核查，或按原表行号和单位写明读数与偏差。');
     add('small','程序预检 · 本次未调用模型 · 本机计算 '+info.elapsedMs+' ms');
     premise.append(card);
   }
 }
 async function loadLedger(){
   const snapshot=fieldsForPreview();
   premise.textContent='正在预检保存的首检表与当前草稿…';
   const info=await api('audit',{id:o.id,rev:o.rev,draft:snapshot,localOnly:true,evidencePreview:true});
   if(snapshot.some((v,i)=>v!==fieldsForPreview()[i]))throw Error('草稿已变更，请重新预检。');
   displayLedger(info);
 }
 const fieldsForPreview=()=>draft.map((_,i)=>$('seg72'+i).value.trim()||'未填写');
 const assist=$('quickAI14');
 const extracted=$('signals14');
 click('quickAI14',async()=>{
   const fields=draft.map((_,i)=>$('seg72'+i));
   if(fields.some(e=>!e.value.trim()))return warn('请补齐八段文字');
   const slots=[assist,preview,$('offline81'),$('audit72'),$('focus16')];
   slots.forEach(b=>b.disabled=true);fields.forEach(f=>f.readOnly=true);
   $('out72').textContent='';
   extracted.textContent='正在本机核对七段凭证线索。首次加载模型可能需要十几秒，未执行完整审核。';
   try{
     await loadLedger();
     const res=await api('audit',{id:o.id,rev:o.rev,draft:fieldsForPreview(),localOnly:true,quickEvidenceAI:true});
     if(!res.advisoryOnly||res.rev!==o.rev||!res.needsHuman||res.items.length!==7)throw Error('速查回执不完整');
     extracted.replaceChildren();
     const cues=res.items.filter(x=>x.code==='C'||x.programHint||x.code==='U');
     const heading=document.createElement('strong');heading.textContent='AI 凭证速查 · '+res.model+' · '+res.seconds+' 秒'+(res.startSeconds>1?'（含启动 '+res.startSeconds+' 秒）':'');
     extracted.append(heading);
     const limit=document.createElement('p');limit.textContent='只提示 D1、D3–D8 的执行与凭证线索。D2 读数见程序预检。可能漏判，不能据此放行。';extracted.append(limit);
     for(const x of cues){
       const item=document.createElement('div');item.style.cssText='background:#fff6ed;border-left:3px solid #9d252e;padding:10px 14px;margin:8px 0;overflow-wrap:anywhere';
       const why=document.createElement('strong');why.textContent='D'+x.section+' · '+(x.hint||'请人工辨别')+' · '+(x.programHint?(x.code==='C'?'模型与程序提示':'程序提示'):x.code==='U'?'模型不确定':'模型提示');
       const span=document.createElement('div');span.textContent=x.quote;
       const jump=document.createElement('button');jump.type='button';jump.textContent='查看 D'+x.section;
       jump.onclick=()=>{const f=fields[x.section-1];f.focus();f.select()};
       item.append(why,span,jump);extracted.append(item);
     }
     if(!cues.length){const p=document.createElement('p');p.textContent='速查没有提出线索。仍须检查原始凭证及复测结果。';extracted.append(p)}
   }catch(e){extracted.textContent='AI 凭证速查未完成。'+e.message+' 请对照原件人工核实。'}
   finally{slots.forEach(b=>b.disabled=false);fields.forEach(f=>f.readOnly=false)}
 });
 click('quick14',async()=>{
   extracted.replaceChildren();
   assist.disabled=preview.disabled=$('offline81').disabled=$('focus16').disabled=$('audit72').disabled=true;
   $('out72').textContent='预检只列出程序能识别的项目。核对全部八段请用完整核查。';
   try{await loadLedger()}catch(e){premise.textContent=e.message}
   finally{assist.disabled=preview.disabled=$('offline81').disabled=$('focus16').disabled=$('audit72').disabled=false}
 });
 click('offline81',async()=>{
   const fields=draft.map((_,i)=>$('seg72'+i)),button=$('offline81');
   if(fields.some(e=>!e.value.trim()))return warn('请补齐八段文字');
   assist.disabled=preview.disabled=button.disabled=$('focus16').disabled=$('audit72').disabled=true;fields.forEach(e=>e.readOnly=true);
   let timer;const began=performance.now();
   $('out72').textContent='正在核对原表与草稿。本机按需核查测量和凭证，可能需要一至两分钟…';
   try{
    extracted.replaceChildren();
    await loadLedger();
    $('out72').textContent='程序预检完成，正在进行完整核查。下方将显示最终审核意见，仍需主管复核。';
    timer=setInterval(()=>{$('out72').textContent='原表预检已完成 · 正在核查语义与凭证 · 已用 '+Math.floor((performance.now()-began)/1000)+' 秒。预检结果仅供参考。'},1000);
    const a=await api('audit',{id:o.id,rev:o.rev,draft:fields.map(e=>e.value),localOnly:true,refresh:$('renew14').checked});
    const mode=a.v14?.status;
    const via=mode==='local'?'原表复算 + 本机 Qwen3.5-9B':mode==='unavailable'?'本机模型未完成，按待核处理':'本机规则复算';
    const panel=$('out72');
    const timing=a.v14?.reused?' · 复用 '+a.v14.ageSeconds+' 秒前的本机结果，本次未推理':a.v14?.parallelViews?' · '+a.v14.parallelViews+' 项独立核查 · 推理 '+a.v14.elapsedSeconds+' 秒':'';
    panel.textContent=via+timing+' · '+(reasons(a)||'未标出明确矛盾')+'。未调用线上模型，必须由主管复核。';
    if(a.v14){
      const box=document.createElement('details'), title=document.createElement('summary'), proof=document.createElement('pre');
      title.textContent='复算依据与本机深度核查';
      proof.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;font:inherit';
      const evidence=[a.v14.evidence], r=a.v14;
      const list=xs=>xs?.map(n=>'D'+n).join('、')||'无';
      for(const w of [...(r.arithmetic||[]),...(r.verifiedRelations||[])]){
        const row=w.rows.map(i=>'M'+String(i).padStart(2,'0')).join('、');
        evidence.push((w.match?'复算一致':'复算冲突')+' · '+row+' · '+w.operation+' · 原文 '+w.draft+w.unit+'，原表 '+w.actual+w.unit+'　「'+w.fragment+'」')
      }
      for(const t of r.signedChecks||[])evidence.push('D'+t.section+' · '+t.reason+'　「'+t.text+'」');
      if(r.awaitingReview)evidence.push('D6 · 复核状态仍为待确认或尚未执行，不能作为通过记录。');
      for(const item of r.jointChecks||[])evidence.push('D2 · '+item.phrase+' · '+item.operation+' · 原句 '+item.expected+item.unit+' · 原表 '+item.actual+item.unit+' · '+(item.match?'相符':'冲突'));
      if(r.clauseNotes){
        evidence.push('分句核验前风险 · '+list(r.beforeClause.local)+'，核验前待核 · '+list(r.beforeClause.manual));
        for(const x of r.clauseNotes)evidence.push('D'+x.section+' · '+x.kind+' · '+x.quote+' · '+x.reason);
      }
      if(r.closedChecks){
        evidence.push('整句核验前风险 · '+list(r.beforeClosed.local)+'，核验前待核 · '+list(r.beforeClosed.manual));
        for(const x of r.closedChecks)evidence.push('D'+x.section+' · '+(x.ok?'核对依据':'待补证据或更正')+' · '+x.span+' · '+x.reason);
      }
      if(r.supplement){
        evidence.push('关系复验前风险 · '+list(r.priorRisks)+'，复验后风险 · '+list(r.beforeClosed?.local||r.beforeClause?.local||a.local));
        for (const [n,checks] of Object.entries(r.supplement)){
          for(const x of checks)evidence.push('D'+n+' · '+(x.match?'关系一致':'关系冲突')+' · 行 '+x.rows.join('、')+' · '+x.operation+' · 原文 '+x.expected+x.unit+'，复算 '+x.actual+x.unit);
        }
      }
      if(r.reviewStatus==='complete'){
        title.textContent='核查依据 · 复核前待核 '+r.previousManual.length+' 段 · 现待核 '+a.manual.length+' 段';
        evidence.push('专项后待核　'+list(r.previousManual),'当前待核　'+list(a.manual),
          '各次语义核查均由同一本机模型完成。意见相符也可能读错，主管仍需对照原单。',
          '测量复核候选行　'+(r.reviewRows.map(i=>'M'+String(i).padStart(2,'0')).join('、')||'未定位'));
        for(const item of r.anchors||[])evidence.push('候选数值 '+item.um+' 微米 · '+item.kind+' · 行 '+item.rows.join('、'));
        for(const [n,why] of Object.entries(r.reviewed))evidence.push('D'+n+' · 已归类　'+why);
        for(const [n,why] of Object.entries(r.outstanding))evidence.push('D'+n+' · 待核　'+why);
        for(const [n,x] of Object.entries(r.focused||{}))evidence.push('D'+n+' · 原句「'+x.quote+'」 · 模型解释　'+x.reason);
        for(const [n,reason] of Object.entries(r.unverified||{}))evidence.push('D'+n+' · 无法采纳　'+reason);
        if(r.focusStatus==='invalid')evidence.push('分段核查未完成，未决项保留。');
      }else if(r.reviewStatus==='invalid')evidence.push('全文核查输出格式异常，保留原始待核项。');
      if(a.v14.actions){
        evidence.push('凭证核查所提示段落　'+(a.v14.actions.map(x=>'D'+x).join('、')||'无'));
        for(const [n,tag] of Object.entries(a.v14.actionDiff||{}))evidence.push('D'+n+' · '+tag+'，请核对执行凭证');
      }
      if(a.v14.deepDecision!==undefined){
        evidence.push('本机第二意见　'+(a.v14.deepDecision==='1'?'疑似矛盾':'未提示冲突')+(a.v14.disagreement?'，与程序存在分歧，必须核实。':'。'));
        evidence.push('程序原始风险段　'+(a.v14.deterministic?.join('、')||'无'));
        evidence.push(a.v14.comparison);
      }
      if(a.v14.triggers.length)evidence.push('复核原因　'+a.v14.triggers.join('、'));
      const labels={math:'测量',intent:'动作'};
      for(const [k,v] of Object.entries(a.v14.opinions||{})){
        for(const [n,msg] of Object.entries(v))evidence.push('D'+n+' · '+(labels[k]||k)+'复核意见　'+msg)
      }
      proof.textContent=evidence.join('\n');
      box.append(title,proof);panel.append(box)
    }
    detail(panel,a)
   }catch(e){$('out72').textContent='核查未完成，请勿据此放行。'+e.message}
   finally{clearInterval(timer);assist.disabled=preview.disabled=button.disabled=$('focus16').disabled=$('audit72').disabled=false;fields.forEach(e=>e.readOnly=false)}
 });
 function showAudit16(result,traces=[],cache=false){
   const box=$('out72');box.replaceChildren();
   const add=(parent,tag,text,cls='')=>{const x=document.createElement(tag);x.textContent=text;x.className=cls;parent.append(x);return x};
   const review=result.followUp||[...result.risks,...result.open];
   const origin=result.model?'赛事专用模型 + 原表':result.brief?'本机初筛':'本机分段复核';
   const n=review.length;
   add(box,'h3',origin+' · '+(n?n+' 段待核':'未发现已知冲突')+' · 待主管复核');
   add(box,'p','按行查证，点击原句返回草稿。本次仅核证，不会改变工单状态或批准放行。');
   if(result.model){
      const cost=traces[0];
      add(box,'p',(!cost?'全部段落可在本地核对，未请求模型':(cache?'复用回执 · 本次未新增请求':'已返回')+' · '+cost.model+' · '+cost.tokens+' tokens · '+(cost.ms/1000).toFixed(1)+' 秒 · 估算 ¥'+Number(cost.yuan).toFixed(6)+'，实际抵扣以账单为准。'),'fine');
   }else add(box,'p',(result.usage?.length?'本机模型核对 '+result.usage.length+' 次':'全程程序复算')+' · '+result.seconds+' 秒 · 未上传','fine');
   if(result.evidenceEcho){
     const x=result.evidenceEcho.source;
     add(box,'p','回执另含 '+x.length+' 行原表标记。它们只用于对照，不写回测量值，原表判定仍由程序复算。','fine');
   }
   if(result.brief&&result.unresolved?.length)add(box,'p','程序未完全覆盖 '+result.unresolved.map(i=>'D'+i).join('、')+'。请人工核实，或在明确选择后进行模型核查。','fine');
   const split=result.disagreements||[];
   for(const item of [...result.items].sort((x,y)=>Number(review.includes(y.section))-Number(review.includes(x.section))||x.section-y.section)){
     const row=document.createElement('div');row.className='audit16row';box.append(row);
     const alert=review.includes(item.section);row.classList.toggle('inspect16',alert);
     add(row,'strong','D'+item.section+'　'+(split.includes(item.section)?(result.brief?'本地证据存在分歧':'程序与模型意见不同'):item.code==='R'?'需补证或纠正':item.code==='U'?(result.brief?'请另行核实':'歧义待核'):'保留复核')+' · '+item.source);
     const btn=add(row,'button','“'+item.quote+'”','jump16');btn.type='button';
     btn.onclick=()=>{const f=$('seg72'+(item.section-1));f.focus();const p=f.value.indexOf(item.quote);if(p>=0)f.setSelectionRange(p,p+item.quote.length);else f.select()};
     add(row,'div',item.note);
     const oblig=result.indirect?.find(it=>it.section===item.section);
     if(oblig)add(row,'div','补查原句“'+oblig.quote+'”　'+oblig.why,'fine');
     if(item.originalNote)add(row,'div','保留模型原意见 · '+item.originalNote,'fine');
     if(item.clauses?.length>1){
       const list=document.createElement('details');
       add(list,'summary','查看这段的 '+item.clauses.length+' 个分句');
       for(const c of item.clauses)add(list,'p',c.key+' · '+({P:'待主管核实',R:'补证或纠正',U:'疑点'})[c.code]+'　'+c.quote+'　'+c.note);
       row.append(list);
     }
   }
   if(result.points?.length)for(const p of result.points)add(box,'div',p.point+'　'+p.measured+' μm　'+p.detail,'fine');
   const save=add(box,'button','导出本次核证清单');save.type='button';
   save.onclick=()=>download(new Blob([JSON.stringify({version:o.rev,items:result.items,points:result.points,review,advisoryOnly:true,release:false,traces:traces.map(({tokens,ms,model,yuan})=>({tokens,ms,model,yuan}))},null,2)],{type:'application/json'}),'工单核证清单.json');
 }
 const focus=$('focus16'),brief=$('brief16');
 click('brief16',async()=>{
    const fields=draft.map((_,i)=>$('seg72'+i));
    if(fields.some(e=>e.readOnly))return;
    if(fields.some(e=>!e.value.trim()))return warn('请补齐八段文字');
    const buttons=[brief,assist,preview,$('offline81'),$('audit72'),focus];
    if(buttons.some(x=>x.disabled&&!x.hidden))return warn('请等待当前核查结束');
    const prior=buttons.map(x=>x.disabled);
    buttons.forEach(x=>x.disabled=true);fields.forEach(e=>e.readOnly=true);
    extracted.replaceChildren();$('out72').textContent='正在本机复算，不联网。';
    try{
       const res=await api('audit',{id:o.id,rev:o.rev,draft:fieldsForPreview(),localOnly:true,brief16:true});
       if(!res.brief||!res.needsHuman||res.rev!==o.rev||res.release)throw Error('无法确认此次初筛的工单版本');
       showAudit16(res);
    }catch(e){$('out72').textContent='初筛中断，须人工复核。'+e.message}
    finally{buttons.forEach((x,i)=>x.disabled=prior[i]);fields.forEach(e=>e.readOnly=false)}
 });
 click('focus16',async()=>{
    const fields=draft.map((_,i)=>$('seg72'+i));
    if(fields.some(e=>!e.value.trim()))return warn('请补齐八段文字');
    const buttons=[assist,preview,$('offline81'),$('audit72'),focus];
    buttons.forEach(x=>x.disabled=true);fields.forEach(e=>e.readOnly=true);
    extracted.replaceChildren();$('out72').textContent='正在核对完整语句，只把未解释的段落交给本机模型。';
    try{
       await loadLedger();
       const res=await api('audit',{id:o.id,rev:o.rev,draft:fieldsForPreview(),localOnly:true,focus16:true});
       if(!res.fast16||!res.needsHuman||res.rev!==o.rev)throw Error('回执已失效');
       showAudit16(res);
    }catch(e){$('out72').textContent=e.message+' 本机预检结果仅供参考。'}
    finally{buttons.forEach(x=>x.disabled=false);fields.forEach(e=>e.readOnly=false)}
 });
 click('audit72',async()=>{
  const fields=draft.map((_,i)=>$('seg72'+i)),out=$('out72'),button=$('audit72');
  if(contestMode&&!$('agree16').checked)return warn('请核实已脱敏并勾选本次同意');
  if(fields.some(e=>!e.value.trim()))return warn('请补齐八段文字');
  assist.disabled=preview.disabled=button.disabled=$('offline81').disabled=focus.disabled=true;fields.forEach(e=>e.readOnly=true);extracted.replaceChildren();out.textContent='正在对照首检记录…';
  try{
   const a=await api('audit',{id:o.id,rev:o.rev,draft:fields.map(e=>e.value),consent:true,contest:contestMode});
   if(a.contest){if(!a.result?.needsHuman||a.rev!==o.rev)throw Error('核证回执已失效');showAudit16(a.result,a.traces,a.cached);return}
   const v=a.result,k=v.block;
   if(a.pending){out.textContent='主管复核中断（'+(a.faults.join('、')||'无完整回执')+'）。已保留原单，请检查连接后在此重试。';return}
   const flag=x=>x===null?'无完整回执':x.length?x.map(i=>'D'+i).join('、'):'未标出冲突';
   out.textContent=(k===null?'模型审核未完成，禁止据此判定通过。':'')+(reasons(v)?'本机发现 '+reasons(v)+'。':'')+(a.cached?'取回已完成结果，本次未新增调用。':'')+'版本 '+a.rev+' · 初审 '+flag(v.before)+' · 核对单位和执行凭证后 '+flag(k)+'。'+
     (v.measured===true?'D2 单项读数与原始测点等值。':v.measured===false?'D2 读数或行号与原件不符。':'')+
     (v.advisory?.length?'保留建议性语句供人核查：'+flag(v.advisory)+'。':'')+(v.retried?'缺项已尝试补查。':'')+'仍需主管复核。'+a.traces.map(t=>t.model+' '+t.tokens+' tokens · ¥'+Number(t.yuan).toFixed(5)).join(' / ');detail(out,v);
  }catch(e){out.textContent=e.message+'。未写入工单。'}
  finally{assist.disabled=preview.disabled=button.disabled=$('offline81').disabled=focus.disabled=false;if(contestMode)$('agree16').checked=false;fields.forEach(e=>e.readOnly=false)}
 });
}
