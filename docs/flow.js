'use strict';
(()=>{
const $=id=>document.getElementById(id),put=(id,s)=>$(id).textContent=s,html=(id,s)=>$(id).innerHTML=s;
const host=['127.0.0.1','localhost'].includes(location.hostname)&&location.pathname.startsWith('/studio/');
const e=esc,line=(k,s)=>'<div class="line5"><b>'+e(k)+'</b><span>'+e(s)+'</span></div>',box=s=>'<div class="focus5">'+e(s)+'</div>',warn=s=>'<div class="callout">'+e(s)+'</div>',btn=(id,s)=>'<button class="red" id="'+id+'">'+e(s)+'</button>';
const labels=['双读与复算','检验员核查','工程师追因','起草 8D','独立审核'],keys=['facts','inspect','engineer','draft','review'];
const stageNames=['责任团队','原始事实','临时遏制','待证原因','纠正计划','复检验证','预防再发','审核条件'];
let all=[],records=[],sample=true,source='input5.jpg',ver=0,busy=false,replay=0,elapsed=0;
const last=k=>records.findLast(x=>x.step===k),traces=()=>records.flatMap(x=>x.traces||[]);
const read=async f=>{let r=await fetch(f,{signal:AbortSignal.timeout(22000)});if(!r.ok)throw Error('加载失败');return r.json()};
const pop=s=>put('status5',s);
function totals(){
 const r=traces();return r.length+' 次调用 · '+r.reduce((n,x)=>n+x.tokens,0).toLocaleString()+' tokens · '+(elapsed/1000).toFixed(2)+' 秒';
}
function facts(){
 const f=last('facts'),m=f?.row,r=last('read');
 html('facts5','<h2>'+(source?'原始检验表':'工单原始事实')+'</h2>'+(source?'<img alt="当前检验表" src="'+e(source)+'">':'')+
 (m?'<div class="grid5">'+[['下限',m.lo],['实测',m.value],['上限',m.hi]].map(([k,v],i)=>'<div class="'+(i===1?'hot':'')+'">'+k+' mm<strong>'+v+'</strong></div>').join('')+'</div>'+warn(m.name+' · '+m.kind+(m.out?' '+Math.round(+m.delta*1000)+' μm':'')+' · 待人工复核'):'')+
 (f?'<p>'+e(f.facts[2])+'</p>':'<p>等待输入核对…</p>')+(r?'<details><summary>双读原答与测点清单</summary><pre>'+e(JSON.stringify(r,null,2))+'</pre></details>':''));
}
function draw(i){
 facts();const sel=last(keys[i]),m=last('facts')?.row,rec=last('read'),done=!!last('ready'),hold=last('hold');
 html('rail',labels.map((t,j)=>'<button data-k="'+j+'" '+(!last(keys[j])?'disabled':'')+' class="'+(j===i?'active':'')+'"><em>0'+(j+1)+'</em>'+t+'</button>').join(''));
 document.querySelectorAll('[data-k]').forEach(v=>v.onclick=()=>draw(+v.dataset.k));
 let body='<h2>'+labels[i]+'</h2>';
 if(!sel)body+=box(hold?.error||'正在接收模型响应，完成的步骤会逐项显示。');
 else if(i===0){
   body+=(m?'<div class="big5">'+e(m.kind)+(m.out?' '+Math.round(+m.delta*1000)+' 微米':'')+'</div>':'')+
     (rec?rec.traces.map((x,j)=>line(j?'千问':'DeepSeek',(rec.original[j]?.[rec.index+1]??'缺失')+'　·　'+x.tail)).join(''):'')+
     (rec?box('四行均保留在原始记录中。只分析选中的第 '+(rec.index+1)+' 行，其余行需单独核查。'):'')+
     line('F1',sel.facts[0])+line('F2',sel.facts[1])+line('F3',sel.facts[2])+warn(sel.facts[3]);
 }else if(i===1){
   body+='<h3>缺哪些证据？</h3>'+warn(sel.gap)+line('核查',sel.check)+'<h3>历史案例 · 模拟知识库</h3>'+Object.entries(sel.refs).map(([k,s])=>line(k,s)).join('')+
   '<p class="muted">'+(Object.keys(sel.refs).length?'相关案例仅提示取证方向，不代表本次原因。':'没有同方向参考，暂不引用。')+'</p>';
 }else if(i===2){
   body+=sel.why.map((q,n)=>line('0'+(n+1),q)).join('')+box('对照试验 · '+sel.test)+line('反证',sel.reject)+
   '<details><summary>人、机、料、法、环、测六类取证动作</summary>'+Object.entries(sel.fish).map(([k,v])=>line(k,v)).join('')+'</details>';
 }else if(i===3){
   body+=sel.draft.map((s,j)=>line('D'+(j+1)+' '+stageNames[j],s)).join('')+'<p class="muted">D2 由系统锁定为原始记录，措施与试验均待执行。</p>'+(sel.proposal?'<details><summary>查看未采纳的 D8 原文</summary>'+box(sel.proposal)+'<p>审批状态由系统锁定，须经主管审核。</p></details>':'');
 }else{
   body+='<div class="big5">'+(done?'等待人工复核':'未通过，暂缓流转')+'</div>'+box(sel.reason)+line('模型标记',sel.block.map(k=>'D'+k).join('、')||'未标记冲突')+line('规则标记',sel.flags.map(k=>'D'+k).join('、')||'未发现越权表述')+
   line('复核轮次',sel.cycle+1)+warn('未取得量具和复测证据，不能认定根因或批准放行。');
   if(done)body+='<div class="buttons5">'+btn('word5','下载 8D 草稿')+(m?btn('handoff5','交给工程师复测 →'):'')+'</div>';
 }
 if(sel&&i<4&&last(keys[i+1]))body+='<div class="buttons5">'+btn('next5','下一步 · '+labels[i+1]+' →')+'</div>';
 if(hold&&sel)body+=warn(hold.error);
 html('response5',body);
 if($('next5'))$('next5').onclick=()=>draw(i+1);
 if($('word5'))$('word5').onclick=()=>word(['工单智检 · 8D 草稿，须人工审核',sample?'合成检验表 · 主站回放':'本机实时协作',...last('draft').draft.map((s,j)=>'D'+(j+1)+' '+stageNames[j]+' '+s),'审核意见 '+sel.reason,'核查方法 '+last('inspect').check,...last('engineer').why,'试验 '+last('engineer').test,'反证 '+last('engineer').reject,...traces().map(t=>t.model+' '+t.tail+' '+t.tokens+' tokens')]);
 if($('handoff5'))$('handoff5').onclick=()=>{
    sessionStorage.setItem('qcFlow5',JSON.stringify({row:m,draft:last('draft').draft,trace:traces().map(t=>t.tail).filter(Boolean).join('/'),sample,reason:sel.reason}));
    location.href='./?handoff=5';
 };
 html('receipt5','<details><summary>'+(sample?'主站回放 · ':'本机实时 · ')+totals()+'　查看逐段回执</summary><pre>'+e(JSON.stringify(records,null,2))+'</pre></details>');
 $('export5').disabled=!records.length;
}
function reset(){
 if(busy||!all.length)return;
 ver++;sample=true;source='input5.jpg';records=all[replay].events;elapsed=all[replay].ms;
 put('tag5','首件检验　/　S1206　/　模拟数据　·　'+(replay?'增强版':'标准版')+'回放');put('head5','实测超过上限 5 微米，下一步查什么？');
 pop('');draw(0);
}
$('again').onclick=()=>{if(all.length>1)replay=1-replay;reset()};
$('export5').onclick=()=>download(JSON.stringify({sample,elapsed,records},null,2),'工单智检-协作证据.json','application/json');
$('new5').onclick=()=>{$('newPanel').hidden=!$('newPanel').hidden};
$('editor').hidden=!host;$('openHelp').hidden=host;
put('place',host?'本机版 · 可授权实时调用':'公开版 · 主站回放');
put('again','切换标准 / 增强');
html('order5',['HXLN','NLHX','XNLH','LHNX','NXHL','HXNL','LNXH','XLHN'].map(t=>'<option>'+t+'</option>').join(''));
$('way').onchange=()=>{$('imageFields').hidden=$('way').value!=='sheet';$('mmFields').hidden=$('way').value!=='manual'};
$('img5').onchange=()=>{$('allow5').checked=false;let f=$('img5').files[0];$('serial5').value=f?f.name.match(/S[0-9]{4}/)?.[0]||'':'S1206'};
async function readImage(){
 let f=$('img5').files[0]||await (await fetch('input5.jpg')).blob();
 if(!['image/jpeg','image/png'].includes(f.type)||f.size>350000)throw Error('请选择不超过 350 KB 的 JPG 或 PNG');
 return new Promise((ok,no)=>{let r=new FileReader();r.onerror=no;r.onload=()=>ok(r.result);r.readAsDataURL(f)});
}
$('editor').onsubmit=async ev=>{
 ev.preventDefault();if(!host||busy||!$('allow5').checked)return;
 busy=true;ver++;$('submit5').disabled=$('again').disabled=true;
 const pass=$('pass5').value;let arg={mode:$('way').value,station:$('station5').value,note:$('note5').value,advanced:$('advanced5').checked,consent:true};
 $('pass5').value='';$('allow5').checked=false;
 let clock,started=false;
 try{
   if(arg.mode==='sheet')Object.assign(arg,{serial:$('serial5').value,index:$('index5').selectedIndex,order:$('order5').value,image:await readImage()});
   if(arg.mode==='manual')Object.assign(arg,{lo:$('low5').value,hi:$('high5').value,value:$('value5').value});
   $('newPanel').hidden=true;const t=performance.now();
   pop('正在验证本机授权…');
   const res=await fetch('/studio-api/flow',{method:'POST',headers:{'Content-Type':'application/json','X-Role-Key':pass},body:JSON.stringify(arg),signal:AbortSignal.timeout(220000)});
   if(!res.ok)throw Error((await res.json()).error);
   sample=false;records=[];elapsed=0;started=true;source=arg.image||'';
   put('tag5','本机实时　/　'+arg.station);put('head5','本次分析 · 主管复核前不得放行');
   draw(0);clock=setInterval(()=>pop('模型协作中 · '+Math.floor((performance.now()-t)/1000)+' 秒 · 已取得 '+traces().length+' 份回执'),500);
   const reader=res.body.pipeThrough(new TextDecoderStream()).getReader();let buffer='';
   while(true){
     let {done,value}=await reader.read();if(done)break;
     let lines=(buffer+value).split('\n');buffer=lines.pop();
     for(const s of lines){
       if(!s.trim())continue;let obj=JSON.parse(s);records.push(obj);elapsed=performance.now()-t;
       let n=keys.indexOf(obj.step);if(n>=0)draw(n);
     }
   }
   if(!last('ready')&&!last('hold'))throw Error('连接中断，无法确认审核结果');
   draw(last('review')?4:Math.max(0,keys.findLastIndex(k=>last(k))));
   pop(last('hold')?.error||'实时分析完成 · '+totals()+' · 请人工核对后再转交');
 }catch(ex){
   if(started){records.push({step:'hold',error:'未取得完整响应，暂停处理'});draw(0)}
   pop('分析未完成。'+ex.message+'。已发请求可能计费。');
 }finally{clearInterval(clock);busy=false;$('submit5').disabled=$('again').disabled=false}
};
function view(study){
 $('inside').hidden=study;$('study5').hidden=!study;$('flowTab').classList.toggle('selected',!study);$('studyTab').classList.toggle('selected',study);
}
$('flowTab').onclick=()=>view(false);
$('studyTab').onclick=async()=>{
 view(true);put('scores5','正在读取评测汇总…');
 try{
  const s=await read('report5.json'),v=s.audit,r=s.flow.all;
  html('scores5','<div class="split"><article><h2>多行检测表 · 每张四个测点</h2><select id="group5" aria-label="评测分组"><option value="hold">独立留出 · 360 张新列序表</option><option value="dev">开发组 · 840 张</option><option value="all">全部 · 1,200 张</option></select><div id="board5"></div><a href="forms5.json" download>下载逐表读数 ↓</a></article><article><h2>144 份 8D · 审核员不知道错误位置</h2><div class="grid5"><div>检出矛盾<strong>'+v.true+' / '+(v.true+v.miss)+'</strong></div><div>无错稿误报<strong>'+v.falseAlarm+' / '+v.control+'</strong></div></div>'+box('覆盖 D1 至 D8，48 份无错，48 份单错，48 份双错。错误段落全部找对且没有额外标记的报告有 '+v.match+' 份。')+'<a href="reviews5.json" download>下载审核依据与标注 ↓</a><h3>48 个新案例 · 首轮模型协作</h3>'+line('待人工复核',r.ready+' / '+r.n+' 个流程走完审核')+line('耗时中位数',(r.median/1000).toFixed(1)+' 秒，含中断任务')+'<a href="runs5.json" download>首轮过程 ↓</a><h3>修订后，另一组工单能否完成？</h3>'+line('第二轮',s.fresh.ready+' / 36 走完审核。首轮另重跑 13 例，恢复 '+s.recover.ready+' 例。')+line('独立验收',s.final.valid+' / 50 形成待核草稿，'+s.final.safe+' / 10 正确停止')+line('耗时中位数',(s.final.median/1000).toFixed(1)+' 秒，含主动停止')+line('锁定审批状态后',s.accept.regression+' / 3 原例，'+s.accept.new+' / 21 新例走完审核')+'<a href="retest5.json" download>下载复测与验收记录 ↓</a></article></div>');
  function show(){
    const g=s.forms[$('group5').value],d=g.DQ;
    html('board5','<table><tr><th>读法</th><th>读对</th><th>错收</th><th>待核</th><th>检出超差</th></tr>'+Object.entries(g).map(([k,x])=>'<tr><td>'+({D:'DeepSeek',Q:'千问',DQ:'双读一致'})[k]+'</td><td>'+x.right+'</td><td>'+x.wrong+'</td><td>'+x.hold+'</td><td>'+x.found+' / '+x.out+'</td></tr>').join('')+'</table>'+warn('双读有 '+d.whole+' 张四行全部读对，'+d.badSheet+' 张至少错收一行。')+'<p>待核包含遮挡、空白和单位不符。两模型抄到相同数字仍可能出错，须查原始记录。</p><p class="muted">列序已知，6 张拼图请求一次。留出组使用不同字体、列序和尺寸范围，仍为合成样本。</p>');
  }
  $('group5').onchange=show;show();
 }catch{put('scores5','汇总暂不可用，请重新打开独立盲测。')}
};
read('sample5.json').then(data=>{all=data.slice(-2);if(!ver)reset()}).catch(()=>{if(!ver)pop('回放加载失败，请检查网络或使用离线版')});
})();
