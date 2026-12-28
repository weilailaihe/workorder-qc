'use strict';
const titles71={retrieve:'取证资料',read:'图片双读',compute:'独立复算',confirmed:'人工核对',inspect:'检验补证',engineer:'工艺追因',incomplete:'补写取证',writer:'8D 起草',review:'独立审核',ready:'转人工',stop:'已暂停'};
function brief71(e) {
 if(e.error)return '<div class="notice">'+esc(e.error)+'</div>';
 if(e.cards)return e.cards.slice(0,2).map(c=>`<p><b>${esc(c.id)} · ${esc(c.source)}</b>　${esc(c.test)}。${esc(c.counter)}。</p>`).join('')||'无匹配资料，等待人工补证。';
 if(e.rows)return rowTable(e);
 if(e.cells)return `<p>两次识别的候选值，单位为微米。缺失或冲突的行须回查原件。</p>`+table(['测点','公称','下限','上限','实测'],e.cells.map((r,i)=>tr([i+1,...(r||['—','—','—','待核'])],!r)));
 if(e.tests)return e.tests.map(t=>`<p><b>第 ${esc(t[0])} 行</b>　${esc(t[1])}</p><p class="red">验证方法　${esc(t[2])}</p>`).join('')+`<p>能推翻共同原因的证据　${esc(e.counter)}</p>`;
 if(e.draft)return e.draft.map((s,i)=>`<div class="line"><b>D${i+1}</b>　${esc(s)}${e.checks?.[i+1]?'<p class="red">'+esc(e.checks[i+1].join('、'))+'</p>':''}</div>`).join('');
 if(e.step==='review')return `<p>模型标记　${esc(e.block.join('、')||'无')}　规则标记　${esc(e.flags.join('、')||'无')}</p>${esc(e.reason)}`;
 if(e.step==='confirmed')return '检验员已确认首检，允许继续。';
 if(e.step==='ready')return '可以交给检验员核对。任何结论均不自动签批。';
 return `<p>${esc(e.missing)}</p><p>${esc(e.check)}</p>`;
}
function receipts71(e){
 return (e.traces||[]).map(t=>`<div class="line"><b>${esc(t.model)}</b> · ${esc(t.route)} · HTTP ${esc(t.http)}<br>${esc(t.at)} · 回执尾号 ${esc(t.tail)}<br>输入 ${esc(t.usage[0])}，输出 ${esc(t.usage[1])} 词元 · ${esc(t.ms)} ms · 估算 ¥${Number(t.yuan).toFixed(8)}</div>`).join('')
}
async function case71(id=0){
 const holder=$('traceView');if(!holder)return;
 const files=['case71-0.json','case71-1.json','demo7.json'];
 const r=await load(files[id]);if(!holder.isConnected)return;
 const ev=r.events, c=ev.find(e=>e.step==='compute'), input=r.input;
 holder.innerHTML=`<div class="row"><h1>逐步核对调用证据</h1><a class="button" href="evidence7.html">查看全部测试</a></div>
 <div class="actions">${['轴套 · 图片双读','阀体 · 漏行补写','铰孔 · 文字单'].map((n,i)=>btn('pick'+i,n,i===id)).join('')}</div>
 <div class="grid"><article><div class="row"><h2>${esc(input.station)} · 模拟首检</h2><b class="tag">主站回放</b></div><p>${esc(input.note)}</p>
 ${id===0?'<label>导入 S1206 示例图，匹配历史调用<input id="source71" type="file" accept="image/jpeg"></label><p id="loaded71" aria-live="polite"><a href="input5.jpg" download>下载原图</a> · 只做本地字节比对。新图片请用本机版。</p><a href="input5.jpg" target="_blank"><img class="sheet71" src="input5.jpg" alt="S1206 首件原表，点击查看大图"></a>':''}
 ${rowTable(c)}
 <small>首检原始行保留。模拟资料不作为根因或签批准据。</small></article>
 <article><div class="row"><h2 id="phase"></h2><span class="tag" id="stageNo"></span></div>
 <div id="phases" class="actions"></div><div id="findings"></div>
 <div class="actions">${btn('prevStep','上一步')}${btn('nextStep','下一步',true)}</div>
 </article></div>
 <article><h2>这张单的调用账</h2><p>${ev.flatMap(e=>e.traces||[]).length} 次模型调用，${r.tokens.toLocaleString()} 词元，含排队 ${r.seconds} 秒，估算 ¥${r.cost.toFixed(6)}。所有金额按当次测试单价计算。</p>
 <a href="${files[id]}" download>下载脱敏记录</a>　${btn('traceprint','打印测试报告')}<p class="fine">核验路径　API 网关 → OpenCSG 主站 → 该次请求尾号。未取得盐城社区认定凭据。账号及券单不公开。</p>
 <div class="print71">${ev.map(e=>'<h3>'+esc(titles71[e.step])+'</h3>'+brief71(e)+receipts71(e)).join('')}</div></article>`;
 for(let j=0;j<3;j++)click('pick'+j,()=>case71(j));
 click('traceprint',()=>window.print());
 let idx=0;
 function focusStage(i){
  idx=i;let e=ev[idx];
  $('phase').textContent=titles71[e.step];$('stageNo').textContent=(1+idx)+' / '+ev.length;
  $('phases').innerHTML=ev.map((t,j)=>btn('stage'+j,titles71[t.step],j===idx)).join('');
  ev.forEach((_,j)=>click('stage'+j,()=>focusStage(j)));
  $('findings').innerHTML=brief71(e)+receipts71(e);
  $('prevStep').disabled=idx===0;$('nextStep').disabled=idx===ev.length-1
 }
 focusStage(id===0?1:id===1?3:2);
 if(id===0)$('source71').onchange=async e=>{
   let f=e.target.files[0];if(!f)return;
   let match=false;
   if(f.size<=350000){
    const a=new Uint8Array(await f.arrayBuffer()), b=new Uint8Array(await (await fetch('input5.jpg')).arrayBuffer());
    match=a.length===b.length&&a.every((v,i)=>v===b[i])
   }
   if(!$('loaded71'))return;
   $('loaded71').className=match?'ok':'notice';
   $('loaded71').textContent=match?'原件一致 · 已匹配历史双读记录，未调用云端。':'无法匹配，仅保留示例记录。新表请用本机实时版。';
   if(match)focusStage(1)
 };
 click('prevStep',()=>focusStage(idx-1));click('nextStep',()=>focusStage(idx+1));
}
function render71(){view.innerHTML='<section id="traceView"></section>';return case71()}
function checkpoint71(ticket,ev){
 $('preview').insertAdjacentHTML('afterbegin',`<div id="gate71" class="notice"><b>人工核对 · 120 秒内决定是否继续</b>${rowTable(ev)}<p>核对原表后继续。停止将保留已发生的调用费用，后续不再调用。</p><div class="actions">${btn('proceed71','与原表一致，继续',true)}${btn('halt71','停止协作')}</div></div>`);
 const respond=async confirmed=>{
   await api('decision',{ticket,confirmed});
   if($('gate71'))$('gate71').textContent=confirmed?'已确认，等待模型返回…':'已请求停止'
 };
 click('proceed71',()=>respond(true));click('halt71',()=>respond(false));
 $('gate71').scrollIntoView({block:'center'})
}
