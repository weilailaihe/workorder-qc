'use strict';
const $=s=>document.getElementById(s),views=typeof document!=='undefined'?$('task'):null,N=['表格组','辅助组'];
let rounds=1,role,seq,data,start,clock,rows=[],assisted=false,used=false;
function saveAs(name,data){
 const link=document.createElement('a');
 link.download=name;link.href=URL.createObjectURL(new Blob([data],{type:name.endsWith('csv')?'text/csv;charset=utf-8':'application/json'}));link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000)
}
function work(seed){
 let z=seed+10564;
 function rand(n){z=(Math.imul(z,1664525)+1013904223)>>>0;return z%n}
 const g='G'+(rand(6)+1),from=(rand(900)+12)*8+1,to=from+503;
 const o=(typeof module!=='undefined'?require('./scale.js')(require('./samples.json')[2]):volumeExample(SAMPLES[2]));o.alert={gauge:g,from,to};o.id='LAB-'+seed;
 for(const [i,r]of o.rows.entries()){
   const part=Math.floor(i/3);r.lot='L'+(2000+seed*4+Math.floor(part/56));r.part='P'+(1000+part);
   r.gauge='G'+(1+((Math.imul(part,1597)+Math.floor(part/7)+seed)%6));
   r.time=i+1;
 }
 for(let i=9999;i>0;i--){let j=rand(i+1);[o.rows[i],o.rows[j]]=[o.rows[j],o.rows[i]]}
 return o
}
function reference(o){
 const x=o.rows.filter(r=>r.gauge===o.alert.gauge&&r.time>=o.alert.from&&r.time<=o.alert.to);
 return {rows:x.length,parts:[...new Set(x.map(r=>r.lot+'/'+r.part))].sort(),batches:[...new Set(x.map(r=>r.lot))].sort()}
}
function startScreen(){
 views.innerHTML='<label>参与者身份<select id="role"><option>普通使用者</option><option>质量工程师</option><option>检验员</option><option>开发者自测</option></select></label><label>匿名顺序号（1 到 999）<input type="number" min="1" max="999" value="1" id="seq"></label><label>长度<select id="runs"><option value="1">体验 · 1 对</option><option value="6">完整试点 · 6 对</option></select></label><p>奇数先用表格，偶数先用辅助。每两位相邻参与者使用相同的两组题，工具顺序互换。</p><button class="active" id="begin">开始第一单并计时</button>';
 $('begin').onclick=()=>{role=$('role').value;rounds=+$('runs').value;seq=+$('seq').value;if(!Number.isInteger(seq)||seq<1||seq>999)return;begin()}
}
function begin(){
 assisted=(seq+rows.length+Math.floor(rows.length/2))%2===0;used=false;
 data=work(1000+Math.floor((seq-1)/2)*12+rows.length);
 const a=data.alert;
 views.innerHTML='<h2>第 '+(rows.length+1)+' 单　'+N[+assisted]+'</h2><output id="elapsed"></output><p>筛选量具 <b>'+a.gauge+'</b>，测量时序 <b>'+a.from+' 至 '+a.to+'</b>，包含端点。核对同一批次中的重复测量，每件只列一次。</p><button id="csv">下载本单 CSV</button>'+(assisted?'<button id="aid">使用本地追溯</button>':'')+'<div id="result"></div><label>命中测量行数<input type="number" min="0" max="10000" id="count"></label><label>待查清单，每行一对批次和件号，可直接粘贴 Excel 两列<textarea id="list" placeholder="L1234　P5678"></textarea></label><label><input type="checkbox" id="interrupted"> 过程中出现中断或其他影响</label><label>额外复核与交接时间（秒，未计入本页计时的部分）<input type="number" min="0" max="7200" value="0" id="extraTime"></label><label>返工次数<input type="number" min="0" max="100" value="0" id="redo"></label><p id="warn"></p><button id="done" class="active">确认清单，结束计时</button>';
 start=Date.now();clock=setInterval(()=>{$('elapsed').textContent='已用 '+Math.floor((Date.now()-start)/1000)+' 秒'},500);
 $('csv').onclick=()=>saveAs(data.id+'.csv','\ufeff批次,件号,量具,测量时序,事件,测点,测量毫米\r\n'+data.rows.map(r=>[r.lot,r.part,r.gauge,r.time,r.source,r.point,r.event].join(',')).join('\r\n'));
 if(assisted)$('aid').onclick=()=>{
    used=true;
    const r=applyScope(data,QC21.inspect(data),QC21),ls=[...new Set(r.trace.gaugeRows.map(i=>data.rows[i-1].lot+'\t'+data.rows[i-1].part))].sort();
    $('result').innerHTML='<aside>命中 '+r.trace.priority+' 行，共 '+ls.length+' 件。请复核后确认。</aside>';
    $('count').value=r.trace.priority;$('list').value=ls.join('\n')
 };
 $('done').onclick=()=>{
   const raw=$('list').value.toUpperCase().trim().split(/\r?\n/).map(s=>s.trim().split(/[\s,/，]+/).join('/'));
   if(!$('count').value||raw.some(s=>!/^L\d+\/P\d+$/.test(s))){$('warn').textContent='请填写行数和两列清单，仅使用模拟编号。';return}
   const handoffSeconds=+$('extraTime').value,rework=+$('redo').value;if(!Number.isSafeInteger(rework)||rework<0||rework>100||!Number.isFinite(handoffSeconds)||handoffSeconds<0||handoffSeconds>7200)return;const elapsed=Math.max(0,(Date.now()-start)/1000),seconds=elapsed+handoffSeconds;clearInterval(clock);
   const g=reference(data),missed=g.parts.filter(p=>!raw.includes(p)),extra=raw.filter(p=>!g.parts.includes(p));
   rows.push({role,seq,elapsed,handoffSeconds,rework,pair:1+Math.floor(rows.length/2),order:rows.length+1,group:N[+assisted],used,caseId:data.id,seconds,interrupted:$('interrupted').checked,count:+$('count').value,correctCount:g.rows,missed,extra,duplicates:raw.length-new Set(raw).size,response:raw,expected:g.parts});
   const second=rows.length===2*rounds;
   views.innerHTML='<h2>'+(second?'本组已记录':'本单已记录')+'</h2><p>本单用时 '+seconds.toFixed(1)+' 秒。</p>'+(second?'<p>记录仅适用于本人的这次模拟任务，不等同于工厂节时。应结合准确性、工具顺序和多位参与者的结果评估。</p><pre id="scores"></pre>':'<button id="second">开始下一单并计时</button>')+'<button id="log">下载本机匿名记录</button>';
   if(!second)$('second').onclick=begin;else $('scores').textContent=rows.map(x=>x.group+'　'+x.seconds.toFixed(1)+' 秒　漏列 '+x.missed.length+' 件，误列 '+x.extra.length+' 件，重复 '+x.duplicates+'，返工 '+x.rework+' 次，行数差 '+(x.count-x.correctCount)).join('\n');
   $('log').onclick=()=>saveAs('QC22-timing-'+seq+'.json',JSON.stringify({study:'QC22-cross-over',rounds,rows},null,2))
 }
}
if(typeof module!=='undefined')module.exports={work,reference};else startScreen();