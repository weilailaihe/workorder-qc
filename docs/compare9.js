'use strict';
const $=id=>document.getElementById(id),view=$('view'),buttons=[...document.querySelectorAll('nav button')];
const table=(titles,rows)=>'<div class="data"><table><thead><tr>'+titles.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const safe=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const load=name=>fetch(name+'.json').then(r=>{if(!r.ok)throw Error(name);return r.json()});
const types=['斜拍','阴影','模糊','模拟改写','低分辨率'];
async function openLab(){
 const [summary,samples,reports]=await Promise.all(['numbers9','hold9','reports9'].map(load));
 function show(k){
  buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===k)));
  if(k===0){
   view.innerHTML='<h1>两个常规模型都把 20.004 mm 判在公差内</h1><p>模拟轴套 YC-009，第二行。两次常规调用都读对了数字。DeepSeek 深度思考发现了越限。</p><section class="two"><div><h2>三次调用使用同一张原图</h2>'+table(['历史调用','实测 mm','判定','尾号'],summary.calls)+'</div><div><h2>图纸要求 20.025 ± 0.020 mm</h2><div class="row"><label>试算值 <input id="mm" value="20.004" inputmode="decimal"></label> mm <button id="edge">改到下限</button></div><output id="status"></output><p id="why"></p><small>试算只改变右侧结果。两家模型也可能同时抄错数字，须回看原表。</small></div></section><a href="index.html#reader">查看原始检测表</a>　<a href="readings.json">逐条回执</a>';
   const calc=()=>{let v=$('mm').value.trim();if(!/^\d{1,4}(\.\d{1,3})?$/.test(v)){$('status').textContent='请输入毫米数值，最多三位小数';$('why').textContent='';return}
    let [a,b='']=v.split('.'),x=Number(a)*1000+Number(b.padEnd(3,'0'));
    $('status').textContent=x<20005?'低于下限 '+(20005-x)+' μm':x>20045?'高于上限 '+(x-20045)+' μm':x===20005||x===20045?'恰好触限，安排复测':'区间内，仍须核实测量条件';
    $('why').textContent='实测 '+x+' μm，允许区间 20005 至 20045 μm。请检查量具校准状态和测量不确定度。'};
   $('mm').oninput=calc;$('edge').onclick=()=>{$('mm').value='20.005';calc()};calc()
  }else if(k===1){
   view.innerHTML='<h1>深度思考答对了，为什么还要复算？</h1><p>125 张模拟表，375 次历史调用，1,000 个测点。同图、同提示词，要求逐行判定。两种常规模式把其中 16 处超差都判为区间内。</p><section>'+table(['方案','判定匹配','超差检出','误报','耗时中位数','模型费 / 表'],summary.methods)+'<p><strong>双读复算的模型费低 '+summary.saving+'%</strong>　相对深度思考，每张节约约 0.0072 元。复算可逐行核对，两条路径的 72 项原始读数都为空。深度思考正确识别了缺值，仍需补测。</p><small>费用按历史单价估算。双读耗时按每张两次调用的较慢值估算，不含后续流程。单模型读数加复算在这批表上也达到相同结果。</small></section><p>为什么保留双读？另测 25 张低清表，两次读数有 3 处分歧。系统提醒人工回查，未增加超差检出。</p>'
  }else if(k===2){
   view.innerHTML='<h1>50 张新模拟表，35 张读对，15 张转人工</h1><p>本机 OCR 读取四行毫米表，核对两种图像处理结果。以下是冻结后测试记录，可切换照片核查每个读数。</p><div class="row">'+types.map((s,i)=>'<button data-t="'+i+'">'+s+'</button>').join('')+'<select aria-label="样本" id="item"></select></div><section class="two"><div><img id="orig" alt="本组模拟首检原件"><small id="explain"></small></div><div id="ocr"></div></section>';
   const pick=()=>{let a=samples[Number($('item').value)],b=$('orig');
    b.hidden=a.id>9705;b.style.display=b.hidden?'none':'block';b.src='probe9-'+a.kind+'.jpg';
    $('explain').textContent=b.hidden?'该单提供数字对照。原件可按编号用 scripts/hold9.py 重建。':'模拟相机扰动与笔迹，未采集现场照片。';
    $('ocr').innerHTML='<h2>'+a.id+'　'+(a.status==='correct'?'整表读数匹配':'暂停，转人工复核')+'</h2>'+table(['下限','上限','原始值','识别值'],a.expected.map((r,i)=>[...r,a.read[i]?.[2]||'待核']))+'<p class="hot">'+safe(a.reason)+'</p><small>转人工时不填入任何推测值。只支持 MIN、MAX、ACT 等宽表格。</small>'};
   $('item').onchange=pick;
   let tt=[...document.querySelectorAll('[data-t]')];tt.forEach((b,i)=>b.onclick=()=>{tt.forEach(v=>v.setAttribute('aria-pressed',String(b===v)));$('item').innerHTML=samples.map((s,j)=>s.kind===i?'<option value="'+j+'">'+s.id+' · '+(s.status==='correct'?'读对':'待核')+'</option>':'').join('');pick()});tt[0].click()
  }else if(k===3){
   view.innerHTML='<h1>8D 整改报告里，哪些结论缺少凭证？</h1><p>100 份项目自拟报告，按整份风险段号是否完全匹配计分。50 份含风险，50 份为计划或核对要求。</p><section class="two"><div><select id="report" aria-label="报告样本">'+reports.map((r,i)=>'<option value="'+i+'">'+r.id+' · '+(r.found.length===r.gold.length?'匹配':'漏项')+'</option>').join('')+'</select><ol id="lines"></ol></div><div><h2>冻结版匹配 92 / 100 份</h2>'+table(['审核规则','整份匹配'],[['8.1 原规则','70 / 100'],['9.0 冻结后新题','92 / 100'],['看错例后同批回放','100 / 100']])+'<div id="compare"></div><small>同批修正结果仅用于回归。没有产生新的云端审核回执，仍由质量主管复核。</small></div></section>';
   const q=$('report');q.value=reports.findIndex(r=>r.id==='R9-018');q.onchange=()=>{let r=reports[q.value],fmt=x=>x.map(n=>'D'+n).join('、')||'无';
    $('lines').innerHTML=r.draft.map((v,i)=>'<li class="'+(r.gold.includes(i+1)?'bad':'')+'">'+safe(v)+'</li>').join('');
    $('compare').innerHTML='<p class="hot">应查 '+fmt(r.gold)+'　冻结版提示 '+fmt(r.found)+'</p><p>修正后提示 '+fmt(r.recheck)+'</p>'};q.onchange()
  }else{
   view.innerHTML='<h1>连接中断，保留原单再复核</h1><p>40 张模拟首检表经过主站调用，首次按预期完成 36 张。另 4 张的重试和续办单独计数。</p><section>'+table(['原单','首次处理','后续处理'],[['S6028','读表中断，重跑至建单后异常','从首检版本续办'],['S6029','补证后连接中断','重跑后归档'],['S6043','建单后断言异常','重跑遇超时，从原单续办'],['S6046','读表中断','重跑检出第 2 行冲突']].map(r=>r))+'<p><strong>新增恢复测试</strong>　连接错误时保留待审核状态，复用原版本。模拟超时和 TLS 错误，两张单都能续办。</p><small>原始异常未保留完整调用栈，不能断言根因。故障注入结果不计入主站实测。</small></section><a href="lab8.html">打开 40 张首检表与首轮结果</a>'
  }
 }
 buttons.forEach((b,i)=>b.onclick=()=>show(i));show(0)
}
openLab().catch(()=>view.textContent='验证记录载入失败。请通过项目网址或本机服务打开。')
