'use strict';
const $=s=>document.getElementById(s),Q=QC21,esc=s=>String(s??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
const money=x=>Number(x).toFixed(6),mm=x=>x==null?'待核':(x/1000).toFixed(3);
let method='guard';let extended=false;let mode='offline',index=0,tab=0,order,r,ms,cloud=null,result=null,session=null,rev=0,busy=false,imported=false,ready=false;
const titles=['三份记录一致，为什么还要复测？','复测合格，初测异常还在吗？','一把量具牵涉多少批次？','客户让步，整改就能结案吗？'];
const labels=['01  三份共同错抄','02  复测覆盖初测','03  量具跨批追溯','04  让步与有效性分开'];
if(REPLAYS[4]){for(const row of REPLAYS[4].order.rows)row.part??=REPLAYS[4].order.part;SAMPLES[4]=REPLAYS[4].order;titles.push('新工序的原件，能支持当前结论吗？');labels.push('05  整句核验首单')}
const defaults=[300,80,12,7,.015,799,3000,20,15,0,0,0];let cfg=defaults.slice();
function msg(s=''){$('msg').textContent=s}
function download(name,data,type='application/json'){
 const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000)
}
let page=0,only=false;
function current(o,restore=null){
 let t=performance.now();Flow.prepare(o);const base=Q.inspect(o),t1=performance.now(),ranked=Q.annotate(base,WEIGHTS),t2=performance.now(),x=Language23.local(applyScope(o,ranked,Q),LEX23),t3=performance.now();ms=t3-t;
 x.timing={inspect:t1-t,rank:t2-t1,trace:t3-t2};
 queue=restore?Flow.restore(o,x,restore):Flow.create(o,x);itemNo=0;
 page=0;only=o.rows.length>500;rev++;extended=false;order=o;r=x;cloud=null;result=null;busy=false;tab=0;ready=false;
 if(mode==='replay'){cloud=REPLAYS[index];result=cloud.guard?Language23.online(r,cloud.claim,cloud.review):cloud.checklist?reconcile(r,cloud.claim,cloud.ref):Q.fuse(r,cloud.claim,cloud.ref)}
 msg();paint()
}
function choose(n){
 index=n;imported=false;current(structuredClone(mode==='replay'?REPLAYS[n].order:SAMPLES[n]))
}
function noteTitle(){
 if(result&&!result.valid)return '无有效核验结果，转人工';if(result&&result.code[2]!==r.code[2]&&!cloud?.statement&&!cloud?.checklist)return '原文与模型意见待核'
 return {齐:'提示齐全，待签认',缺:'未满足条件',查:'依据不足'}[result?.code[2]??r.code[2]]
}
const prior=()=>r.trace.gaugeRows.map(n=>[order.rows[n-1],n]);
function ruler(line){
 const {lo,hi,readings:[a],e}=line;if([lo,hi,a,e].includes(null)||hi<=lo)return '<p>未能无损换算为整数微米，回查原表。</p>';
 const span=Math.max(hi-lo,Math.abs(e-a),3),min=Math.min(lo,e,a)-.24*span,max=Math.max(hi,e,a)+.24*span;
 const u=n=>40+610*(n-min)/(max-min),out=e<=lo||e>=hi;
 return '<svg role="img" aria-label="初测原件与登记值在公差带上的位置" class="chart" viewBox="0 0 690 213"><rect fill="#edeeed" x="35" y="91" width="620" height="28" rx="3"/><rect x="'+u(lo)+'" y="91" width="'+(u(hi)-u(lo))+'" height="28" fill="#d1e6dd"/>'+[lo,hi].map((x,i)=>'<path stroke="#518272" stroke-width="1.5" d="M'+u(x)+' 80v55"/><text x="'+u(x)+'" y="156" font-size="15" text-anchor="middle" fill="#326251">'+(i?'上限 ':'下限 ')+mm(x)+'</text>').join('')+
 '<g fill="'+(out?'#a51f32':'#1e6855')+'"><path d="M'+u(e)+' 42v62" stroke="currentColor" stroke-dasharray="4 3"/><circle cx="'+u(e)+'" cy="105" r="7"/><text x="'+Math.max(90,Math.min(u(e),600))+'" y="32" text-anchor="middle" font-size="18" font-weight="bold">原件 '+mm(e)+'</text></g>'+
 '<path d="M'+u(a)+' 106v65" stroke="#273745" stroke-dasharray="4 3"/><rect x="'+(u(a)-5)+'" y="100" width="10" height="10" fill="#273745"/><text x="'+Math.max(102,Math.min(u(a),588))+'" y="198" font-size="16" text-anchor="middle">登记 '+mm(a)+' mm</text></svg>'
}
function summary(){
 const x=r.lines.find(x=>x.error||x.limit||x.repeatBad)||r.lines[0],l=order.rows[x.i-1],a=x.readings,d=x.e!==null&&x.lo!=null&&x.hi!=null?Math.min(x.e-x.lo,x.hi-x.e):null;
 let lead=d===null?'精度待核对':d<0?'原始读数越限 '+(-d)+' μm':d===0?'原始读数触限':x.error?'来源待核对':'原始读数在区间内';
 if(x.repeatBad)lead='复测结果待核对';if(order.alert)lead=r.trace.invalidAlarm?'追溯条件缺失，全部待查':'按量具编号与测量时间回查';
 let t='<div class="bar row between"><h2>'+lead+'</h2><span class="tag">'+esc(l.point)+' · '+esc(l.source)+'</span></div>';
 if(r.trace.priority&&(order.alert||x.repeatBad||r.trace.priority>1||x.limit&&d>0))t+='<div class="body callout">共 '+r.trace.priority+' 行优先复核。'+esc([...new Set(r.flags.map(a=>a.reason))].join('。'))+'</div>';if(order.alert)t+='<div class="body tint stack"><p>量具 '+esc(order.alert.gauge)+' 异常区间 '+esc(order.alert.from)+' 至 '+esc(order.alert.to)+'，含起止时刻。定位 '+r.trace.affectedParts+' 件，另有 '+r.trace.unknownRows.length+' 行信息不全。最多展示前 150 行，可在测量原表分页核对。</p>'+table(['测量行','批次','件号','时间序','测点'],prior().slice(0,150).map(([a,n])=>[n,a.lot,a.part,a.time,a.point]))+'</div>';
 else t+='<div class="tint body">'+ruler(x)+'</div><div class="body"><div class="grid3">'+['纸表登记','检测导出','报告抄件'].map((n,i)=>'<div><small>'+n+' / mm</small><div class="numeral">'+mm(a[i])+'</div></div>').join('')+'</div>'+
 '<div class="callout"><b>独立采集原件　'+mm(x.e)+' mm</b><br>'+esc(l.repeat?'后续复测 '+l.repeat+' '+(l.repeatUnit||l.unit||'单位待核')+'，初测单独核对。':x.error?(r.flags.filter(f=>f.row===x.i).map(f=>f.reason).join('。')):'一致性只证明数值相符，不能证明量具与来源相互独立。')+'</div><small>按整数微米核算。独立来源由导入方声明，程序不能鉴真。触限和越限均需复核。</small></div>';
 return t+'<div class="body row between"><small>涉及 '+r.batches.length+' 个量具关联批次　·　'+r.trace.records+' 行检测数据</small><button data-go="2" class="primary">查看决定性原文 →</button></div>'
}
function table(head,records,cls=[]){
 return '<div class="scroll"><table><thead><tr>'+head.map(n=>'<th>'+esc(n)+'</th>').join('')+'</tr></thead><tbody>'+records.map((row,i)=>'<tr class="'+(cls[i]?'bad':'')+'">'+row.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
}
function detail(){
 const flagged=x=>x.error||x.limit||x.linked||x.unresolved||x.repeatBad;
 const items=only?r.lines.filter(flagged):r.lines,end=Math.max(1,Math.ceil(items.length/100));
 page=Math.max(0,Math.min(end-1,page));const rows=items.slice(100*page,100*(page+1));
 const tools='<div class="row"><button id="only">'+(only?'全部测量行':'只看待核行')+'</button><button id="prev" '+(page?'':'disabled')+'>上一页</button><span>'+(page+1)+' / '+end+' 页 · 共 '+items.length+' 行</span><button id="next" '+(page+1>=end?'disabled':'')+'>下一页</button></div>';

 return '<div class="body stack"><h2>测量原件逐行复算</h2><p>初测、独立原件、复测分开保留。红行需要回看。</p>'+tools+table(['行','批次','件号','测点','下限','上限','三份登记','采集','复测','来源','核对'],rows.map(x=>{let i=x.i-1,a=order.rows[i];return [i+1,a.lot,a.part,a.point,mm(x.lo),mm(x.hi),x.readings.map(mm).join(' / '),mm(x.e),a.repeat!=null&&a.repeat!==''?a.repeat+' '+(a.repeatUnit||a.unit||'单位待核'):'—',a.source,[x.limit?'触限或越限':'',x.error?'来源待核':'',x.linked?'量具关联':'',x.unresolved?'关联待核':'',x.repeatBad?'复测待核':''].filter(Boolean).join('、')||'未见数值差异']}),rows.map(flagged))+'<small>数值换算为 mm 展示，复测保留原文。超出微米精度则转人工。单位、图纸、量具和测点清单还需查原件。</small></div>'
}
function evidence(){
 let n=r.selected;let title=noteTitle();
 let html='<div class="body stack"><div class="row between"><h2>'+r.kind+'</h2><span class="tag">'+title+'</span></div><p>核对 '+esc(order.lot)+' · '+esc(order.part)+' · '+esc(order.station)+' · '+esc(order.rev)+'，按有效对象取最新登记序。先核对原文再作处置。</p>';
 for(const q of r.notes){
  let active=q===n;
  html+='<div class="note '+(active?'active':'')+'"><div class="row between"><b>第 '+q.i+' 行　'+esc(q.source)+'</b><small>序 '+esc(q.seq)+' · '+esc(q.role)+' · '+esc(q.form)+'</small></div><p class="action">'+q.parts.map(a=>active&&q.kept.includes(a)?'<mark>'+esc(a.quote)+'</mark>':esc(a.quote)).join('。')+'</p><p><small>'+esc(active?q.reason:q.mismatch.length?'不属于本次范围，差异字段 '+q.mismatch.join(' / '):'早期记录或登记序冲突')+'</small></p><details><summary>查看原始逐字引用与位置</summary><p>'+esc(q.text)+'</p>'+q.parts.map(a=>'<small>'+a.tag+' ['+a.start+', '+a.end+')　'+esc(a.quote)+'</small>').join('<br>')+'</details></div>'
 }
 if(n?.analysis?.events.length)html+='<h3>原文如何影响本件</h3>'+table(['对象','原文片段','处理依据'],n.analysis.events.map(z=>[z.object,z.quote,z.reason]));
 if(mode==='offline'&&n)html+='<details '+(index>=11?'open':'')+'><summary>修改选中原文，比较核对结果</summary><p>只在本机切换。将从待办起点重算，请先保存已有记录。</p><textarea id="editProof" maxlength="1500" aria-label="修改当前候选原文">'+esc(n.text)+'</textarea><div class="row"><button class="primary" id="judgeAgain">重新核对</button><button data-go="5">查看交接</button></div></details>';
 return html+'<small>字符位置采用 UTF-16，从 0 开始，右端不含。亮色文字仅供定位，其他段落可展开回查。</small></div>'
}
function draft(){
 const pin=r.selected,missing=r.flags.length,actions=r.jobs.slice();
 if(result?.task&&!actions.includes(result.task))actions.push('复查 '+result.task);
 if(result&&(!result.valid||result.code[2]!==r.code[2]))actions.push('交叉复审原文与模型意见');
 return [['D1　责任分工','质量主管牵头，检验岗回查原件，工艺岗验证整改。'],['D2　问题描述',order.product+' · '+order.lot+'，'+r.lines.length+' 行中 '+r.trace.priority+' 行需优先复核，含 '+missing+' 项数值或来源提示。'],['D3　临时控制',r.batches.length?'回查批次 '+r.batches.join('、')+'，记录实物位置和隔离凭证。':'核对受影响产品和流转去向，实物处置由责任人确认。'],['D4　原因分析','对照初始读数、抄录路径与量具校期。根因待验证。'],['D5　纠正措施',actions.join('。')],['D6　有效性复验',r.kind+' · '+noteTitle()+'。'+(pin?'第 '+pin.i+' 行 '+pin.source+'「'+pin.text+'」':'未能定位唯一凭证。')+' 核对对象为 '+order.lot+' / '+order.part+'。'+(pin?.block?pin.block.reason+'。':'')+'让步不能替代整改验证，需另查连续三批与同类复发。'],['D7　预防复发','保留独立事件号与初测记录，更新受控版并核实工位签收。'],['D8　结案','未批准。补证完成后由授权人员签字。']]
}
function report(){return '<div class="body stack"><div class="row between"><h2>8D 复核单</h2><span class="tag">草稿 · 不能放行</span></div>'+draft().map(([d,t])=>'<div><h3>'+d+'</h3><p>'+esc(t)+'</p></div>').join('')+'<div class="row"><button id="md" class="primary">导出 8D 草稿</button><button id="packet">导出证据包</button><button id="print">打印</button></div><small>导出含本机原文和凭证编号。外发前请脱敏。</small></div>'}
function economics(){
 return '<div class="body stack"><h2>复核工作量与回本测算</h2><p>本单 '+r.trace.records+' 行，程序完成 '+r.trace.checks+' 项登记与原件比对，建议优先阅读 '+r.trace.priority+' 行测量和 '+r.trace.focus+' 条最新凭证。优先阅读量不能直接换算为节省工时。</p><div class="split">'+['月工单量','综合人工成本（元 / 小时）','受益单 Excel 用时（分钟）','受益单辅助后用时（分钟）','调用费（元 / 单）','月订阅费（元）','一次性实施费（元）','受益工单比例（%）','其余单增加耗时（秒）','首年培训（元）','月维护费（元）','可取消的月度 Excel 费用（元）'].map((a,i)=>'<label>'+a+'<input min="0" max="1000000" type="number" step="any" data-cost="'+i+'" value="'+cfg[i]+'"></label>').join('')+'</div><div class="callout" id="calc"></div><p class="muted">所有输入均为可调假设。未测得工厂真实工时或采购意愿。</p><a href="study.html" target="_blank" rel="noopener">开始匿名交叉计时实验 ↗</a><details><summary>如何进行公平的人工对照</summary><p>两组使用相同的数字化表格，对照组允许公式、筛选和复制。先分配难度一致的不同工单，再交换工具。两组都完成核算、定位原件和导出异常清单。记录用时、遗漏、返工和人员背景，不能把抄写时间计入节省。</p><button id="study">导出空白对照记录表</button></details></div>'
}
function calc(){
 if(!$('calc'))return;
 try{
 const z=budget23(cfg),f=t=>t===null?'不适用':t.toFixed(3)+' 秒';
 $('calc').innerHTML='<h3>'+(z.net>0&&cfg[7]&&cfg[0]&&cfg[1]?'可做配对试点，先核误判再计时':'当前假设下不建议采购')+'</h3><p>首年摊销后月净额 '+z.net.toFixed(2)+' 元。可接受的最高月费 '+(z.top<0?'为零仍亏损':z.top.toFixed(2)+' 元')+'。按相同构成每月保本工单量 '+(z.quantity??'不适用')+'。</p><p>每张受益单至少需净省 '+f(z.burden)+'，包含其余工单的额外开销。</p><small>固定其他参数，受益比例变化时每张受益单的保本要求</small>'+table(['比例','保本节时'],z.mix.map(([p,x])=>[p+'%',f(x)]))
 }catch(x){$('calc').textContent=x.message}
}
function sidebar(){
 let n=r.selected,steps=[
  ['范围提取',order.product+' / '+order.lot+' / '+order.rev+'，共 '+r.trace.notes+' 条凭证。'],
  ['测量核算',r.lines.length+' 行，优先复核 '+r.trace.priority+' 行。'+(r.batches.length?'量具关联 '+r.batches.length+' 批。':'')],
  ['证据定位',n?'第 '+n.i+' 行，登记序 '+n.seq+'。'+noteTitle():'缺少唯一有效位置，转人工。'],
  ['反证审核',r.against.length+' 条其他记录状态不同。'+(result?.reason.join('。')||(r.counter?'建议再核对支撑意见的原件。':'核对范围和版本后再引用。'))],
  ['8D 复核单','草稿已整理，'+r.jobs.length+' 项复核任务。未签批。']
 ];
 let b='<div class="row between panelTitle"><h2>审核路径</h2><small>本地 '+ms.toFixed(1)+' ms</small></div>'+steps.map(([s,d],i)=>'<div class="trace"><span class="disc">'+(i+1)+'</span><div><details '+(i===1||i===2||tab===2&&i===3?'open':'')+'><summary>'+s+'</summary><p>'+esc(d)+'</p></details></div></div>').join('');
 if(r.partitionVerified)b+='<div class="note"><b>分组数量已核对</b><p>各组之和与全批件数相符。仍需查看逐件复验结果，件数相符不能证明全部合格。</p></div>';
 if(r.learning)b+='<div class="note"><b>离线凭证建议 · '+esc(r.code[2])+'</b><p>'+esc(r.localReason)+'</p><small>仅核查凭证条件，不代表工件合格。</small></div>';
 if(r.timing)b+='<details><summary>查看耗时与核算范围</summary><p>范围、数值与分句合计 '+r.timing.inspect.toFixed(2)+' ms。原文排序 '+r.timing.rank.toFixed(2)+' ms。影响追溯 '+r.timing.trace.toFixed(2)+' ms。未计入页面渲染和人工时间。</p><p>'+esc(order.id)+' · '+r.trace.records+' 行测量，'+r.trace.notes+' 条凭证，'+r.trace.checks+' 项比对。</p></details>';
 if(mode==='live'&&n){
  const criteria=[['本件','实物分离','完成登记','措施生效'],['主管本人','正式签字','本轮验证','有效结论'],['正式件','全批覆盖','逐件复验','全部合格'],['客户书面','无条件','整批覆盖','批准仍有效']];
  b+='<details><summary>人工复核清单</summary><p>'+criteria[order.kind].join(' · ')+'</p></details>'
 }
 if(mode==='live'&&!session?.enabled)b+='<div class="callout">当前为静态预览，未连接本机网关。可用离线模式或查看历史回执。</div><a href="review.html#live">本地实时服务启动方式</a>';
 if(mode==='live'&&session?.enabled&&n&&!cloud){
  b+='<label>核对方式<select id="chooseMethod"><option value="guard" '+(method==='guard'?'selected':'')+'>按当前原件整句核对</option><option disabled value="statement" '+(method==='statement'?'selected':'')+'>整句判断与原文绑定</option><option disabled value="checklist" '+(method==='checklist'?'selected':'')+'>四项编码对照</option></select></label>';
  if(r.counter)b+='<label class="row"><input type="checkbox" id="optional" '+(extended?'checked':'')+'>若首答为齐，再向同一模型询问四项依据（增加一次调用）</label><small>未开启时，高风险齐全建议转人工。两次意见都不能替代签批。</small>';
  b+='<div class="note"><b>待发送的唯一原文</b><p>'+esc(n.text)+'</p><label class="row"><input type="checkbox" id="consent" '+(ready?'checked':'')+'>仅向 OpenCSG 发送以上已脱敏模拟材料</label><button class="primary big" id="ask" '+(busy||!ready?'disabled':'')+'>'+(busy?'核对中…':'调用指定模型')+'</button></div>'
 }
 if(queue.items.length||queue.unknown.length)b+='<button class="big" data-go="5">逐件交接 · '+queue.items.length+' 件 / 待查 '+queue.unknown.length+' 行</button>';
 if(mode==='offline'&&r.selected)b+='<p>离线模式只提示风险，单靠自由文本不确认齐全。可核对原件或在本机服务上选择实时模型。</p>';if(r.selected?.block)b+='<div class="callout">'+esc(r.selected.block.reason)+'。模型不能覆盖这条限制。</div>';
 if(cloud){
   if(cloud.guard)b+='<div class="callout"><b>协作核对 · '+esc(result.code[2])+'</b><p>'+esc(result.reason.join('。'))+'</p>'+(cloud.review?'<small>'+esc(cloud.review[0])+' · 1 具备 / 0 缺失 / 2 待核</small><p>'+esc(cloud.review[1])+'</p>':'')+'</div>';
   if(cloud.statement)b+='<div class="note"><b>整句核验</b><p>模型判断当前凭证的状态。所引原句和补查任务由程序绑定，待人工签认。</p></div>';
   if(mode==='replay'&&index===10)b+='<div class="callout">第二轮模型原答为齐，原件实际写着验证不通过。新版本保留原答，把冲突交给主管核实。回执为 60 单合并调用。</div>';
   if(mode==='replay'&&[8,9].includes(index))b+='<div class="callout">'+(index===8?'首轮离线误报齐全。现将实物状态和登记状态分别检查。':'首轮对分箱件数误报待查。现核算分项与合计，再查逐件结论。')+' 同一批次计费用时对应 60 单。</div>';
   if(mode==='replay'&&index===6)b+='<div class="callout">此单标准为齐。模型把已被更改单替代的旧意见判为存疑，仍需人工复核。此处保留首次回执。</div>';
   if(mode==='replay'&&index===3&&REPLAYS[3].revision)b+=cloud.checklist?'<button id="earlier">查看原始误判</button>':'<div class="callout">首轮模型把已批准误判为缺证，原始记录保留。<button id="revision">查看修正实测</button></div>';
   if(cloud.checklist){
     const groups=[['当前对象','实物隔离','登记','措施生效'],['主管本人','签字','本轮验证','认可有效'],['本批正式件','全数','逐件复验','合格'],['客户书面','无条件','覆盖整批','已批准']];
     b+='<div class="note"><b>逐项证据核验</b>'+groups[order.kind].map((l,i)=>'<p>'+l+'　'+({'1':'具备','0':'未满足','2':'待查'}[cloud.claim[3][i]])+'</p>').join('')+'</div>';
   }
   const calls=cloud.receipts,fee=calls.reduce((s,x)=>s+x.fee,0);
   b+='<div class="callout"><b>'+(mode==='replay'?(index===10?'第二轮批量回执 · 修后回放':index>=8?'首轮批量回执 · 修后回放':index>=6?'v23 单张实测 · 已知题':'历史实测回放'):calls.some(x=>x.cache)?'已验证缓存':'本次请求已返回')+(cloud.checklist?' · 四项核验':cloud.statement?' · 整句判定':' · 首轮记录')+' · '+esc(cloud.claim[0])+'</b><p>「'+esc(result.quote)+'」</p><p>补查 '+esc(result.task)+'</p><small>'+esc(cloud.model)+'<br>'+calls.map(x=>'尾号 '+esc(x.tail)+' · '+x.seconds.toFixed(2)+' s · '+(x.input+x.output)+' tokens').join('<br>')+'<br>回执估算 ¥'+money(fee)+'，以账单为准</small>'+(cloud.ref?'<p>反证复核 '+esc(cloud.ref.join(' · '))+'</p>':'')+'</div>'
 }
 b+='<button class="primary big" data-go="'+(tab===3?4:3)+'">'+(tab===3?'测算回本条件':'查看 8D 复核单')+'</button>';
 if(order.id==='DEMO-10000'&&!imported&&tab!==5)b+='<button class="big" id="fullcsv">导出相同的万行 CSV 作对照</button>';
 if(mode==='offline'&&!imported)b+='<button class="big" data-mode="replay">查看真实模型回执</button>';
 return b
}
function paint(){
 if(result&&(!result.valid||result.code[2]!=='齐'))Flow.attach(queue,order,r,true);
 $('origin').textContent=(mode==='replay'?'历史实测 · 不发请求':mode==='live'?session?.enabled?'本地服务 · 发送前需确认':'实时入口 · 当前仅本地':'本机离线 · 不发请求')+'　/　'+(imported?'导入数据':'模拟数据')+'　/　'+order.id;
 $('headline').textContent=imported?'核对新工单':titles[index];$('sub').textContent=order.product+'　·　'+order.lot+'　·　'+order.station+'　·　'+order.part;
 $('cases').innerHTML=(imported?'<option value="-1">当前导入工单</option>':'')+labels.map((t,i)=>mode==='replay'&&!REPLAYS[i]?'':'<option value="'+i+'">'+t+'</option>').join('');
 $('cases').value=String(imported?-1:index);
 document.querySelectorAll('#modes button').forEach(x=>{x.classList.toggle('on',x.dataset.mode===mode);x.setAttribute('aria-pressed',String(x.dataset.mode===mode))});
 $('nav').innerHTML=['异常概览','测量原表','原文与反证','8D 复核单','收益测算','逐件交接'].map((x,i)=>'<button class="'+(i===tab?'on':'')+'" data-go="'+i+'">'+x+'</button>').join('');
 $('left').innerHTML=[summary,detail,evidence,report,economics,handoff][tab]();$('side').innerHTML=sidebar();calc();
 if($('chooseMethod')){$('chooseMethod').disabled=busy;$('chooseMethod').onchange=e=>{method=e.target.value;ready=false;paint()}}
 if($('optional'))$('optional').onchange=e=>{extended=e.target.checked;ready=false;paint()};
 if($('consent'))$('consent').onchange=e=>{ready=e.target.checked;$('ask').disabled=!ready||busy};
 document.querySelectorAll('[data-cost]').forEach(x=>x.oninput=()=>{cfg[+x.dataset.cost]=x.value===''?NaN:+x.value;calc()})
}
async function ask(){
 if(busy||mode!=='live'||!session?.enabled||!ready||!r.selected)return;
 const id=++rev;busy=true;paint();msg('正在请求证据核验。本地计算已完成。');
 try{
  const response=await fetch('/api/review',{method:'POST',headers:{'Content-Type':'application/json','X-Session':session.token},body:JSON.stringify({method,text:r.selected.text,kind:order.kind,local:r.code[2],counter:extended&&r.counter}),signal:AbortSignal.timeout(47000)});
  if(id!==rev)return;if(!response.ok)throw Error();
  const x=await response.json();if(id!==rev)return;cloud=x;result=x.guard?Language23.online(r,x.claim,x.review):x.statement?Q.fuse(r,x.claim,x.ref):reconcile(r,x.claim,x.ref);tab=2;msg(noteTitle())
 }catch(e){if(id===rev){msg('未取得完整回执，结果转人工，保留本地核算。未自动重发。');result=Q.fuse(r,null,null)}}
 finally{if(id===rev){busy=false;ready=false;paint()}}
}
function evidenceText(){
 return JSON.stringify({version:'23.0',handoff:queue,mode,order,local:r,cloud,result,report:draft(),approved:false},null,2)
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.mode){let m=b.dataset.mode;if(m===mode)return;const priorMode=mode;mode=m;if(m==='replay')choose(REPLAYS[index]&& !imported?index:0);else if(priorMode==='replay')choose(index);else current(order,queue);return}
 if(b.dataset.go!=null){tab=+b.dataset.go;paint();window.scrollTo(0,0);return}
 switch(b.id){
 case 'many':mode='offline';index=2;imported=false;current(volumeExample(SAMPLES[2]));break;
 case 'prev':page--;paint();break;
 case 'next':page++;paint();break;
 case 'only':page=0;only=!only;paint();break;
 case 'fullcsv':download('events.csv','\ufeff'+Flow.csv(order),'text/csv');break;
 case 'revision':cloud=REPLAYS[3].revision;result=reconcile(r,cloud.claim,cloud.ref);paint();break;
 case 'earlier':cloud=REPLAYS[3];result=Q.fuse(r,cloud.claim,cloud.ref);paint();break;
 
 case 'ask':ask();break;
 case 'judgeAgain':{
    if(!r.selected||!$('editProof')||mode!=='offline')return;
    if(queue.log.length&&!window.confirm('重算会清空现有交接记录，确定已保存吗？'))return;
    const next=structuredClone(order);next.notes[r.selected.i-1].text=$('editProof').value;
    imported=true;current(next);tab=2;paint();msg('已核对修改后的原文，未发送请求');break
 }
 case 'getJSON':download('sample.json',JSON.stringify(SAMPLES[0],null,2));break;
 case 'getCSV':download('sample.csv','\ufeff'+Flow.csv(SAMPLES[1]),'text/csv');break;
 case 'study':download('study.csv','\ufeff匿名代号,岗位,专业背景,任务序号,组别A到D,工具版本,数据摘要,批次工件,接单秒,核算秒,复查秒,交接秒,返工秒,中断秒,错判,遗漏,危险误齐,错误沿用,结论,备注\r\n','text/csv');break;
 case 'md':download('8D-review.md','# '+order.id+' · 8D 复核草稿\n\n'+draft().map(x=>'## '+x[0]+'\n\n'+x[1]).join('\n\n')+'\n\n尚未签批。','text/markdown');break;
 case 'packet':download(tab===5?'handoff.json':'review.json',tab===5?Flow.packet(order,queue):evidenceText());break;
 case 'print':print();break;
 case 'apply':try{
    let file=JSON.parse($('raw').value),o=file.handoff?file.order:file;Flow.prepare(o);Q.inspect(o);
    let prev=mode;try{mode=mode==='replay'?'offline':mode;current(o,file.handoff||null)}catch(err){mode=prev;throw err}
    imported=true;paint();$('upload').close()
 }catch(x){$('problem').textContent='导入未应用。'+x.message}break
 }
});
$('cases').onchange=e=>{if(+e.target.value>=0)choose(+e.target.value)};
$('load').onclick=()=>{$('problem').textContent='';$('raw').value=JSON.stringify(order,null,2);$('uploadFile').value='';$('upload').showModal()};
$('uploadFile').onchange=async e=>{
 try{let f=e.target.files[0];if(!f)return;if(f.size>64000000)throw Error('文件超过 64 MB');let text=(await f.text()).replace(/^\ufeff/,'');
 let data=/\.csv$/i.test(f.name)?Flow.parseCSV(text):JSON.parse(text);$('raw').value=data.handoff?JSON.stringify(data):JSON.stringify(data,null,2);$('problem').textContent='已读取。CSV 将独立核验测量数据，不使用旧工单凭证。'}catch(x){$('problem').textContent=x.message;$('raw').value=''}
};
if(REPLAYS[5]){SAMPLES[5]=REPLAYS[5].order;titles.push('这份凭证，四个条件都满足吗？');labels.push('06  数量核对回放')}
if(REPLAYS[6]){SAMPLES[6]=REPLAYS[6].order;titles.push('更改单推翻初审，模型能读懂吗？');labels.push('07  单张实测错例')}
if(REPLAYS[7]){SAMPLES[7]=REPLAYS[7].order;titles.push('全检和全合格，差在哪一步？');labels.push('08  全检未全过')}
if(REPLAYS[8]&&REPLAYS[9]){for(let n of [8,9])SAMPLES[n]=REPLAYS[n].order;titles.push('实物已锁，隔离登记成功了吗？','分箱数量不同，需要重做复验吗？');labels.push('09  隔离登记失败','10  分箱合计核算')}
if(REPLAYS[10]){SAMPLES[10]=REPLAYS[10].order;titles.push('签了字，就等于验证通过吗？');labels.push('11  有签字，未通过')}
{
 const base=structuredClone(SAMPLES[3]);base.id='QC-A17';base.notes=[base.notes.at(-1)];
 base.notes[0].text='客户书面无条件批准全批让步。但'+base.part+'不在本批批准范围内。';
 SAMPLES.push(base);titles.push('整批获批，为什么这一件仍要补证？');labels.push('12  本件被排除');
}
const query=new URLSearchParams(location.search);
choose(SAMPLES[+query.get('case')]?+query.get('case'):0);
if(query.get('mode')==='replay'&&REPLAYS[index]){mode='replay';choose(index)}
if([0,1,2,3,4,5].includes(+query.get('tab'))){tab=+query.get('tab');paint()}
if(location.hostname==='127.0.0.1')fetch('/api/session',{cache:'no-store'}).then(x=>x.json()).then(x=>{session=x;paint()}).catch(()=>{});

async function exportPage(){
 const root=document.createElement('div');root.style.cssText='width:1280px;background:#f6f6f5;font:16px "Microsoft YaHei",sans-serif;color:#24252a';
 const style=document.createElement('style');
 const css=document.querySelector('style').textContent;
 style.textContent=css.replace(/:root/g,'.pageRoot')+' .pageRoot *{animation:none!important;transition:none!important} .pageRoot footer{display:none} .pageRoot header{position:static} .pageRoot button{font-size:15px}';
 root.style.cssText+=';--red:#a51f32;--line:#e2e1df;--dim:#67686b;--soft:#fff4f1';root.className='pageRoot';root.append(style);
 for(let el of document.querySelectorAll('body>header,body>main'))root.append(el.cloneNode(true));
 root.querySelectorAll('select').forEach(el=>{const s=document.createElement('span');s.className='tag';s.textContent=el.options[el.selectedIndex]?.text||'当前工单';el.replaceWith(s)});
 root.querySelectorAll('input').forEach(el=>{const s=document.createElement('span');s.textContent=el.getAttribute('data-cost')!=null?cfg[+el.dataset.cost]:' ';el.replaceWith(s)});
 const s=new XMLSerializer().serializeToString(root);
 const uri='<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1600"><foreignObject width="1280" height="1600">'+s+'</foreignObject></svg>';
 const img=new Image();img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(uri);await img.decode();
 const c=document.createElement('canvas');c.width=1280;c.height=1600;const ctx=c.getContext('2d');ctx.fillStyle='#f6f6f5';ctx.fillRect(0,0,1280,1600);ctx.drawImage(img,0,0);
 const out=await new Promise(res=>c.toBlob(res));if(!out)throw Error();download('QC23-'+mode+'-'+index+'-'+tab+'.png',out,'image/png')
}
$('snapshot').onclick=()=>exportPage().catch(()=>msg('此浏览器无法导出视图，可打印复核单。'));
