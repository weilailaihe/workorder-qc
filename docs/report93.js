'use strict';
// This static page checks a structured claim. The full free-text reviewer lives in app/review93.py.
function report93(k=0){
 top91('数字抄对了，报告结论却写反了','D2 问题描述核对　/　选取一句草稿，修改测量值或方向，核对报告与原表。演练只检查所选句式。');
 const examples=[
  ['整单误判','30.000','30.050','30.062','全部合格'],
  ['触限误判','20.000','20.100','20.000','低于下限'],
  ['缺少批次依据','18.500','18.700','18.620','批次结果'],
  ['待核假设','18.500','18.700','18.620','核查建议']];
 const [,lo,hi,x,initial]=examples[k];
 const options=['全部合格','低于下限','高于上限','限内','触限','批次结果','核查建议'];
 main.innerHTML+=buttons(examples.map(v=>v[0]),'sample',k)+
 '<div class="grid"><article><h2>原表与草稿　<small>模拟首检 · mm</small></h2><div class="fields">'+
 el('low93','下限',lo)+el('high93','上限',hi)+el('read93','第 2 点实测',x)+
 '</div><label>报告中的说法<select id="claim93">'+options.map(s=>'<option'+(s===initial?' selected':'')+'>'+s+'</option>').join('')+
 '</select></label><p id="quote93"></p><small>另两个点均在限内。只提供首件的三个测点，没有客户或批次凭证。</small></article>'+
 '<article><h2>核对依据</h2><div id="decision93" aria-live="polite"></div><button id="correct93">改成与证据一致的表述</button></article></div>'+
 '<div id="evidence93"></div>';
 const inputs=['low93','high93','read93','claim93'].map(id=>$(id));
 const statement=inputs[3],fix=$('correct93'),quote=$('quote93'),box=$('decision93');
 function update(){
  fix.hidden=true;
  quote.textContent='';
  let a,b,v;
  try{[a,b,v]=inputs.slice(0,3).map(t=>um(t.value));if(a<=0||b<=a||v<=0)throw Error()}
  catch{box.textContent='请补全三个正数，最多三位小数，下限须小于上限。';return}
  const kind=v<a?'低于下限':v>b?'高于上限':v===a||v===b?'触限':'限内';
  const chosen=statement.value,batch=chosen==='批次结果',plan=chosen==='核查建议';
  const bad=batch||(!plan&&(chosen==='全部合格'?kind!=='限内':kind!==chosen));
  quote.textContent='D2　'+(plan?'建议核对客户反馈，并调取全检记录。':batch?'客户反馈本批不良率达 8%，现场确认有 36 件超差。':chosen==='全部合格'?'三个测点均在限内，首件合格。':'第 2 点实测 '+mm(v)+' mm，'+chosen+'。');
  const delta=Math.min(v-a,b-v);
  const detail=delta===0?'实测恰好等于'+(v===a?'下限':'上限'):delta<0?kind+' '+(-delta)+' μm':'距最近限值 '+delta+' μm';
  box.innerHTML='<div class="hint '+(bad?'':'ok')+'"><b class="big">'+(batch?'请补充凭证':bad?'D2 结论冲突':plan?'保留核查建议':'本句与数据一致')+'</b><br>'+ (batch?'仅凭三个首检值，无法确认不良率、批量件数和客诉。':plan?'建议核实的事项尚未执行，不写成既成事实。':'第 2 点'+detail+'。')+'</div><p>测点复算　<b>'+kind+'</b>　'+(kind==='限内'?'仍需核对其余记录。':'请隔离复测，修订文字不能代替复测。')+'</p>';
  fix.hidden=!bad;
  fix.onclick=()=>{statement.value=batch?'核查建议':kind;update()};
 }
 for(const input of inputs)input.oninput=update;
 for(const b of main.querySelectorAll('[data-sample]'))b.onclick=()=>report93(Number(b.dataset.sample));
 update();
 const area=$('evidence93');
 Promise.all(['replay93.json','comparison93.json'].map(f=>fetch(f).then(r=>r.json()))).then(([replay,comparison])=>{
  const scores=t=>comparison.cases.filter(r=>r[t]===r.expected).length;
  const counts=t=>replay.rows.filter(v=>JSON.stringify(v[t])===JSON.stringify(v.reference)).length;
  const d2=t=>replay.rows.filter(v=>v.reference.includes(2)&&v[t].includes(2)).length;
  const mismatches=replay.rows.filter(v=>JSON.stringify(v.first)!==JSON.stringify(v.reference));
  const stages=x=>x.map(n=>'D'+n).join('、')||'无';
  area.innerHTML='<div class="grid"><article><h2>120 份报告　<small>DeepSeek 单一来源命题</small></h2>'+
   table('指标|v9.2 首轮|v9.3 同题回放',[['段号完全匹配',counts('first')+' / 120',counts('replay')+' / 120'],['D2 风险命中',d2('first')+' / 16',d2('replay')+' / 16']])+
   '<small>原始答案随题交付。修订已看过错例，回放成绩不能代表新题表现。</small><details><summary>展开首轮差异</summary>'+
   table('原序号|参考|首轮|回放',mismatches.map(v=>[v.n,stages(v.reference),stages(v.first),stages(v.replay)]))+
   '</details></article><article><h2>Excel 也能做对吗？</h2><p>固定措辞下，Excel 公式匹配 '+scores('excel')+' / '+comparison.cases.length+' 条，本地规则匹配 '+scores('v93')+' / '+comparison.cases.length+' 条。公式能复算边界，工作台还会给出冲突位置，并记录退回与复测。</p><a href="baseline93.xlsx" download>下载 Excel 对照表</a>　<a href="replay93.json" download>匿名逐单结果</a><p><small>没有工程师整单对照数据，无法推算工时收益。</small></p></article></div>';
 }).catch(()=>{area.textContent='无法读取对照记录，请通过本地服务打开演示。'});
}
