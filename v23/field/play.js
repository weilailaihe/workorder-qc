'use strict';
const by=id=>document.getElementById(id),body=by('content'),report=by('notice');
let seed=0,order=0,round=0,ph=0,t0=null,last=0,d,diff,arm,base,log=[],attempts=[],packet,tries=0,idx;
const btn=(id,text)=>'<button id="'+id+'">'+text+'</button>';
const options=(name,list)=>'<label>'+name+'<select id="pick"><option value="">请选择</option>'+list.map(t=>'<option>'+t+'</option>').join('')+'</select></label>';
const table=(heads,rows)=>'<div class="scroll"><table><tr>'+heads.map(h=>'<th>'+h+'</th>').join('')+'</tr>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</table></div>';
const phases=['提取原件','确认适用性','回查更正行','复核岗位','接班签收'];
const stamp=()=>performance.now();
function present(){
 by('stage').textContent='第 '+(round+1)+' / 2 单　'+arm+'　'+(ph+1)+' / 5　'+phases[ph];
 const o=d.doc;
 let html='<h2>'+o.id+'　'+o.lot+' / '+o.part+'　'+o.station+'　'+o.rev+'</h2>';
 if(ph===0)html+='两种方式都定位到 '+base.source+'。选出对应原件，交给下一岗。'+table(['编号','批次','件号','版本','登记序'],o.notes.map(n=>[n.source,n.lot,n.part,n.rev,n.seq]))+options('原件',o.notes.map(n=>n.source));
 if(ph===1)html+='<blockquote>'+base.text+'</blockquote><p>'+(base.hint?'工作台建议 <b>'+base.hint+'</b>。'+base.why:'脚本已定位原文。请自行核对生效时间和授权范围。')+'</p>'+options('全批无条件让步凭证',['齐','缺','查']);
 if(ph===2)html+='<p>下限 6.002，上限 6.022 毫米。请核对两版采集记录。两边均提示 <b>'+diff.read+'</b> 需要复核。</p>'+table(['编号','原值','更正值'],d.revision.rows.map((r,i)=>[r.source,o.rows[i].event,r.event]))+options('更正行',o.rows.map(n=>n.source));
 if(ph===3)html+='<p>仓库去向凭证未变。依赖分析提示 '+diff.reopen.join('、')+' 需要复核。请确认交接范围。</p>'+options('重开岗位',['检验、仓库、工艺、主管','检验、工艺、主管','检验','仓库、主管']);
 if(ph===4)html+='<h3>接班人核对　'+packet.id+'</h3><p>交班记录注明检验岗改派给 Q'+(idx+3)+'。请选出最新责任人，上一版为 Q'+(idx+2)+'。</p><blockquote>凭证 '+packet.source+' · '+packet.state+'　更正 '+packet.read+'　重开 '+packet.roles+'</blockquote>'+options('接班责任人',idx%2?['Q'+(idx+2),'Q'+(idx+3)]:['Q'+(idx+3),'Q'+(idx+2)]);
 body.innerHTML=html+'　'+btn('next',ph===4?'记录交接结果':'确认并继续');
 by('next').onclick=advance
}
function start(){
 idx=seed+round*8;arm=(round+order)%2?'工作台':'现有脚本';packet={id:'QX-'+(500+idx)};attempts=[];tries=0;ph=0;
 last=t0=stamp();d=Lab.input(idx);
 const f=o=>arm==='工作台'?Lab.tool(o,weights31,lex31,d.doc):Lab.baseline(o);
 base=f(d.doc);diff=f(d.revision);present()
}
function advance(){
 const key=['source','state','read','roles','owner'][ph],v=by('pick').value;if(!v)return;
 packet[key]=v;const ok=!Lab.outcome(idx,packet).includes(key),now=stamp();
 attempts.push({phase:phases[ph],answer:v,ok,ms:Math.round(now-last)});last=now;
 report.textContent='';
 if(!ok){tries++;report.textContent='答案与这组模拟原件不符，退回核对，继续计时。';return}
 if(++ph<phases.length){present();return}
 log.push({arm,idx,packet:structuredClone(packet),attempts:structuredClone(attempts),rework:tries,ms:Math.round(now-t0)});t0=null;
 if(++round===1){by('stage').textContent='首单已完成，休息时间单列排除';body.innerHTML=btn('again','开始另一张工单');by('again').onclick=start;return}
 by('stage').textContent='配对完成 · 本轮模拟操作';
 const delta=log.find(x=>x.arm==='现有脚本').ms-log.find(x=>x.arm==='工作台').ms;
 body.innerHTML=table(['阶段',...log.map(x=>x.arm+' / 秒')],phases.map(n=>[n,...log.map(x=>(x.attempts.filter(a=>a.phase===n).reduce((s,a)=>s+a.ms,0)/1000).toFixed(2))]).concat([['合计',...log.map(x=>(x.ms/1000).toFixed(2))],['退回次数',...log.map(x=>x.rework)]]))+
 '<p>脚本减工作台 '+(delta/1000).toFixed(2)+' 秒。包含退回与阅读，不含实际工厂数据准备。该差值不会自动写入下方测算。</p>'+btn('export','下载两单及逐步计时')+'　<a href="lab.html">更换任务组</a>';
 by('export').onclick=()=>{const a=document.createElement('a');a.download='QC23-双班对照.json';a.href=URL.createObjectURL(new Blob([JSON.stringify({simulation:true,seed,order,log,delta},null,2)],{type:'application/json'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)}
}
body.innerHTML='<p>每单五步，计时包含纠错。请选择操作顺序，下一位使用相反顺序和另一组题。</p><div class="line"><label>操作顺序<select id="seq"><option>先脚本，后工作台</option><option>先工作台，后脚本</option></select></label><label>等难度任务组<select id="seed">'+Array.from({length:8},(_,i)=>'<option>组 '+(i+1)+'</option>').join('')+'</select></label>'+btn('begin','开始第一单')+'</div>';
by('begin').onclick=()=>{order=by('seq').selectedIndex;seed=by('seed').selectedIndex;start()};
setInterval(()=>{by('clock').textContent=t0===null?'':((stamp()-t0)/1000).toFixed(1)+' 秒 · 退回 '+tries+' 次'},250);
function update(){
 const nodes=['save','extra','fixed','fee','share'].map(by),[a,b,c,d,e]=nodes.map(n=>Number(n.value));
 if(nodes.some(n=>n.value===''||!n.checkValidity())){by('econ').textContent='请输入非负数，受益比例不超过 100%。';return}
 const q=Lab.economics(300,80,a,b,c,d,e/100);
 by('econ').textContent='月净额 '+q.net.toFixed(2)+' 元。'+(q.minimum===null||q.minimum>1?'按当前节时无法保本。':'至少 '+(100*q.minimum).toFixed(2)+'% 的工单受益才保本，约 '+Math.ceil(300*q.minimum)+' 单。')+(q.limit===null?'':'当前比例下，每张受益单至少需省 '+q.limit.toFixed(2)+' 秒。')
}
by('calc').oninput=update;update()
function compare31(i){
 const a=archive31[i],o=a.doc;
 const r=Language23.local(applyScope(o,QC21.annotate(QC21.inspect(o),weights31),QC21),lex31);
 const reasons=['账面有记录，实物仍和正常货物放在一起。','实物已封存，登记写入没有完成。','两组共 1,851 件，单看数量和复验结果没有缺项。'];
 by('comparison').innerHTML='<blockquote>'+a.source+'</blockquote>'+table(['原始工单','冻结离线','冻结协作','标准状态','当前离线'],[[o.id,a.local,a.cloud,a.target,r.code[2]]])+'<p>'+reasons[i]+' '+(r.selected.block?.reason||'模型原答有误，仍需核对原件。')+'</p>';
 Array.from(by('choices').children).forEach((x,k)=>x.className=k===i?'':'dim')
}
by('choices').innerHTML=['有登记，仍混放','已封存，未存档','两筐数量相加'].map((x,i)=>btn('compare'+i,x)).join('');
for(let i=0;i<3;i++)by('compare'+i).onclick=()=>compare31(i);
compare31(0)
