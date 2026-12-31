'use strict';
function pair91(){
 top91('工单智检比 Excel 多解决了什么？','现有练习只比较手动录入和预填复核。两种操作的差异同时包含抄录和判断，无法单独衡量 AI 的贡献。');
 main.innerHTML+=fieldPlan92()+`<div class="hint"><b>已做的可用性测试</b>　项目方 1 人完成 10 张钢销表，另有 1 次中止。首次尝试漏填读数，完成场次中有 1 单漏选处置。由此改进录入提示和处置提醒。</div>`;
 let key='qc-lab91',data=JSON.parse(localStorage.getItem(key)||'[]');
 const write=()=>localStorage.setItem(key,JSON.stringify(data));
 for(const v of data)if(v.state==='计时中')v.state='中止';write();
 const total=data.filter(v=>v.state==='完成'),good=total.filter(v=>v.entries.every(a=>!a.errors));
 const diff=good.map(v=>v.entries.reduce((a,e)=>a+(e.mode==='手工'?1:-1)*e.seconds,0)).sort((a,b)=>a-b);
 const median=diff.length?(diff[Math.floor(diff.length/2)]+diff[Math.floor((diff.length-1)/2)])/2:null;
 main.innerHTML+='<div class="grid"><article id="task"><p><a href="study92.html">体验钢销录入与复核 →</a></p><h2>两单操作练习</h2>'+el('who','参与者代号，使用英文字母或数字','')+'<p><label><input id="agree" type="checkbox"> 同意记录匿名操作时间、答案和纠错次数，仅保存在本机</label></p><button class="hot" id="start">随机分组并开始</button><p>仅测试录入、超差判断及建议填写。含纠错计时，未计入现场取样、等候与实际处置。</p></article><article><h2>两单练习记录</h2>'+table('状态|组数',[['完成',total.length],['首答均正确',good.length],['中止',data.length-total.length]])+'<p>首答均正确的时间差中位数　'+(median===null?'暂无':median.toFixed(1)+' 秒')+'</p><button id="download">导出匿名数据</button><p>工具备用 ·  <a href="field9.html">两单计时器</a>。仅支持两单配对，不能直接完成三组工程师对照。</p></article></div>';
 $('download').onclick=()=>save('pair91',data);
 const rng=n=>crypto.getRandomValues(new Uint32Array(1))[0]%n;
 $('start').onclick=()=>{
  if(!$('agree').checked||!/^[a-zA-Z0-9]{1,12}$/.test($('who').value)){$('err').textContent='请填写匿名代号并确认同意';return}
  const methods=rng(2)?['手工','辅助']:['辅助','手工'];
  const v={who:$('who').value,start:new Date().toISOString(),state:'计时中',methods,entries:[]};data.push(v);write();
  function stage(){
   let mode=methods[v.entries.length],auto=mode==='辅助',p=rng(4),z=rng(2)?'偏高':'偏低';
   const rows=Array.from({length:4},(_,i)=>{let l=12000+rng(18000);return ['M0'+(i+1),mm(l),mm(l+40),mm(i===p?l+(z==='偏高'?41:-1):l+5+rng(31))]});
   const task=$('task'),e={mode,rows,errors:0,attempts:[],start:new Date().toISOString()};
   v.current=e;write();let begin=performance.now(),redo;
   task.innerHTML='<h2>第 '+(v.entries.length+1)+' 单　/　'+mode+'</h2>'+table('点位|下限|上限|实测 mm',rows,auto?p:-1)+'<div class="fields">'+el('point','D2 越限点号',auto?rows[p][0]:'')+el('value','实测 mm',auto?rows[p][3]:'')+el('diff','偏差绝对值 μm',auto?'1':'')+'</div><p>与表中量具数据核对后，选择方向与 D3 处置建议。</p><select id="dir"><option>方向</option><option>偏低</option><option>偏高</option></select> <select id="action"><option>选择措施</option><option>直接放行</option><option>隔离复测</option></select><p><button class="hot" id="done">提交复核</button> <button id="abort">中止并记录</button></p><strong id="result"></strong>';
   if(auto){$('dir').value=z;$('action').value='隔离复测'}
   $('abort').onclick=()=>{e.elapsed=(performance.now()-begin)/1000;v.state='中止';write();pair91()};
   $('done').onclick=()=>{
    const t=performance.now(),ans=['point','value','diff','dir','action'].map(id=>$(id).value.trim());
    const ok=ans[0].toUpperCase()===rows[p][0]&&ans[1]===rows[p][3]&&ans[2]==='1'&&ans[3]===z&&ans[4]==='隔离复测';
    e.attempts.push({ans,ok,sec:(t-begin)/1000});
    if(!ok){redo??=t;e.errors++;write();$('result').textContent='请核对点号、三位小数、偏差和处置。计时继续。';return}
    e.seconds=(t-begin)/1000;e.redo=redo?(t-redo)/1000:0;v.entries.push(e);delete v.current;
    if(v.entries.length===2){v.state='完成';write();pair91()}else{write();stage()}
   }
  }
  $('err').textContent='';stage()
 }
}
