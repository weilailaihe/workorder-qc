'use strict';
const el=id=>document.getElementById(id);
function diff(){
 const x=el('reading').value.trim(),match=/^(\d{1,6})(?:\.(\d{1,3}))?$/.exec(x);
 const delta=match?Number(match[1])*1000+Number((match[2]||'').padEnd(3,'0'))-59889:NaN;
 el('conflict').textContent=!match?'请填写毫米数，最多三位小数。':delta?'暂停交接 · 第 2 行比原表'+(delta>0?'高':'低')+' '+Math.abs(delta)+' μm。请核对检验员原件。':'两份读数一致 · 超差仍在，转交检验员复核。'
}
el('reading').oninput=diff;
el('align').onclick=()=>{el('reading').value='59.889';diff()};
el('again').onclick=()=>{el('reading').value='59.890';diff()};diff();
async function read(n){const r=await fetch(n+'8.json');if(!r.ok)throw Error();return r.json()}
async function openLab(){
 const [s,data]=await Promise.all([read('summary'),read('records')]);
 const sel=el('select'),failed=s.forms.failed;
 data.form.forEach((arr,i)=>sel.add(new Option('S'+(i+6010)+'　'+(failed.includes(i)?'首轮未完成':arr.at(-1).step==='closed'?'已归档':'资料冲突，已停止'),String(i))));
 let cursor=0;
 function render(){
  const i=Number(sel.value),a=data.form[i],b=data.back[i],c=data.resume[i];
  const label=t=>t.at(-1).step==='closed'?'已归档':t.at(-1).error||'停止';
  el('route').textContent='首次运行 · '+label(a)+(b?'　重新运行 · '+label(b):'')+(c?'　从原工单继续 · '+label(c):'');
  el('raw').textContent=JSON.stringify({首次:a,重试:b,续办:c},null,2);
 }
 sel.onchange=render;sel.value='1';render();
 el('failed').onclick=()=>{sel.value=String(failed[cursor++%failed.length]);render()};
 const cards=[
 ['测点换算','12 个工位、160 张混合单位模拟单。千问单独输出的判别和超差量全部正确 '+s.fresh.exact+' 张，整数微米程序复算正确 160 张。该指标不评价归因。'],
 ['逐段核查','D 组批量原序 '+s.new.n.hit+'/200，重排 '+s.new.s.hit+'/200，单审 '+s.new.u.hit+'/100。D1 分工修正后，用同一批单审答复回放匹配 '+s.fixed[3].u[0]+'/100，含 4 份未获得完整回执。调整审核提示后，E 组另取 120 份新措辞，匹配 '+s.solo.hit+' 份，缺失 '+s.solo.missing+' 份。两组难度不同。'],
 ['暂停与误放','同一批 120 份提案，模型初测对 40 份合规暂停误报 '+s.risk.false+' 份。明确字段含义并提供程序复算行号后，另一模型误报 '+s.guided.false+' 份，在 80 份违规中识别 '+s.guided.detected+' 份，另有 11 份无答。模型与提示同时变化。'],
 ['图像复核','钢板同一留出集从 587 增至 595 / 634。8.0 线束实验对断股只判对 32 / 68，25 张判为正常。48 张困难图的裁切复核命中 '+s.visual.cropped+' 张，不能凭此自动放行。']
 ];
 el('bench').innerHTML='<div class="two">'+cards.map(([k,t])=>'<article><h3>'+k+'</h3>'+t+'</article>').join('')+'</div>';
}
openLab().catch(()=>{el('bench').textContent='记录暂未加载，请使用在线链接或离线包内的启动脚本。'});
