/* Read two independent transcriptions before looking at reference labels. */
const Reader=(()=>{
 const codes={内:'区间内',边:'边界',外:'超差',缺:'缺项',核:'转人工'};
 const id=i=>'M'+String(i+1).padStart(2,'0');
 const norm=v=>{
   if(['?','—','',null,'-'].includes(v))return '?';
   const s=String(v);if(!/^\d{1,4}(\.\d{1,3}0*)?$/.test(s)||Number(s)>9999)return '!';
   return Number(s).toFixed(3);
 };
 function pick(trace,k){
   const a=Array.isArray(trace?.out)?trace.out.filter(z=>Array.isArray(z)&&z.length===5&&z[0]===k):[];
   if(a.length!==1)return ['!','!','!','?'];
   return [...a[0].slice(1,4).map(norm),String(a[0][4]).slice(0,1)];
 }
 function compare(c,i){
   const k=id(i),d=pick(c.D,k),q=pick(c.Q,k),t=pick(c.T,k);
   let r=null;
   if(d.slice(0,3).every((v,j)=>v===q[j]&&v!=='?'&&v!=='!')){
     try{r=QC.check(...d.slice(0,3))}catch{}
   }
   const result=!r?'核':r.out?'外':r.border?'边':'内';
   return {k,d,q,t,r,result};
 }
 return {compare,codes,id};
})();
if(typeof document!=='undefined')(()=>{
 const {compare,codes,id}=Reader;
 const pad=n=>String(n).padStart(3,'0'),mm=n=>Number(n).toFixed(3),name=m=>m==='D'?'DeepSeek':'Qwen';
 let pack,selected,index=1,delta=0,current,view=[],page=0,live;
 function redraw(){
  if(!selected||$('reader').hidden)return;
  const c=selected,{d,q,r,k,result,t}=compare(c,index);
  const shift=r?(Number(d[2])*1000+delta)/1000:0;
  current=r?QC.check(d[0],d[1],mm(shift)):null;
  $('goLab').hidden=!!c.live||c.n!==9||index!==1||!!delta;
  const h=current,original=!delta,conflict=d[3]===q[3]&&r&&d[3]!==result;
  put('tag',c.live?'本机服务　/　授权图片　·　主站实时识别':'精加工首检　/　模拟检测表 YC-'+pad(c.n)+'　·　'+k);
  put('title',!original?'试改读数后，判定会怎么变？':!r?'这一行先交给检验员核对':conflict&&d[3]==='内'&&r.out?'两家模型都判区间内，读数却超限 '+Number((+r.delta*1000).toFixed(3))+' 微米':conflict?'两个模型答案相同，仍要核对公差':d[3]!==q[3]?'两个模型意见不同，回到原始测点':'对照原始检测表，逐行核验读数');
  put('readingTitle',k+'　模型判定');
  put('sourceKind',c.live?'OpenCSG · 本机调用':'OpenCSG · 回执回放');
  for(const el of document.querySelectorAll('[data-row]')){
   const yes=+el.dataset.row===index;el.classList.toggle('hot',yes);el.setAttribute('aria-pressed',String(yes))
  }
  html('opinions',[d,q].map((a,i)=>'<div class="readOpinion"><b>'+name(i?'Q':'D')+' · 常规</b><div>'+(codes[a[3]]||'待核实')+'</div><small>'+(d[1]!==q[1]?'公差 ±'+esc(a[1])+' mm':d[0]!==q[0]?'公称 '+esc(a[0])+' mm':'实测 '+(isFinite(+a[2])?a[2]+' mm':'读数缺失'))+'</small></div>').join(''));
  $('sensitivity').hidden=!r;
  $('send8').disabled=!r||!original||(!r.out&&!r.border);
  put('send8',!original?'还原实测值后再转单':!r?'须补测或核对原表':!r.out&&!r.border?'此测点在区间内':'将 '+k+' 转入 8D 整改 →');
  if(!r){
   html('ruling','<b class="call">暂停计算，转人工</b><p>'+(d[1]!==q[1]?'两份公差不同。请调取清晰原图，核对图纸版本和限值。':'读数不一致、缺项或格式异常。保留两份原答，补测前不自动填值。')+'</p>');
  }else{
   const v=h.out?h.kind+' '+Number((+h.delta*1000).toFixed(3))+' 微米':h.kind;
   const note=h.out?'先隔离复测。请查量具分辨力与校准状态，仅凭读数无法确认零件不合格。':h.border?'读数恰在限值上，标记复测。':'保留读数，仍由检验员决定处置。';
   html('ruling','<small>'+(original?'独立复算':'本地试算')+'　·　'+d[0]+' ± '+d[1]+' mm</small><b class="call '+(!h.out?'insideOk':'')+'">'+v+'</b><span class="calcline">'+mm(shift)+' mm　'+(h.out?(shift<Number(h.lo)?'&lt; 下限 '+mm(h.lo):'&gt; 上限 '+mm(h.hi)):'∈ ['+mm(h.lo)+', '+mm(h.hi)+']')+'</span><p>'+note+'</p>');
   put('tryValue',mm(shift));$('minus').disabled=shift<=0;
   put('changeHint',original?'每次调整 1 微米，原始记录保持不变。':'仅本地试算。上方模型回执和原始工单均未改变。');
  }
  html('answers',['D','Q','T'].filter(m=>c[m]).map(m=>{
    let a=c[m],b=[d,q,t]['DQT'.indexOf(m)];
    return '<p>'+esc(pack.models[m])+(m==='T'?' · 深度思考对照':'')+'<br>'+esc(JSON.stringify((a.out||[]).find(x=>x?.[0]===k)||'该行缺失'))+'<br>尾号 '+esc(a.tail)+' · '+a.usage.reduce((x,y)=>x+y,0)+' tokens · '+(a.ms/1000).toFixed(1)+' 秒</p>'
  }).join(''));
 }
 window.showReading=redraw;
 function choose(c,i){
  selected=c;index=i;delta=0;
  $('scan').src=c.image;$('book').value=c.live?'new':String(c.n);
  put('scanNote',c.live?'请按行号核对原图。读数未经人工确认。':'点选原图任意一行，或选择下方测点。单位为毫米。');
  let angle=c.n%5===1?2.4:0;
  html('guides',c.live?'':Array.from({length:8},(_,j)=>'<button data-row="'+j+'" aria-label="原表 '+id(j)+'" style="top:'+((210+56*j)/754*100)+'%;transform:rotate('+angle+'deg)"></button>').join(''));
  html('rowPick',Array.from({length:8},(_,j)=>'<button data-row="'+j+'">'+id(j)+'</button>').join(''));
  document.querySelectorAll('[data-row]').forEach(el=>el.onclick=()=>{index=+el.dataset.row;delta=0;redraw()});
  redraw();
 }
 $('minus').onclick=()=>{delta--;redraw()};$('plus').onclick=()=>{delta++;redraw()};$('original').onclick=()=>{delta=0;redraw()};
 $('book').onchange=e=>{let v=e.target.value;choose(v==='new'?live:v==='125'?pack.stress[0]:pack.cases[+v],v==='9'?1:v==='0'?4:0)};
 $('send8').onclick=guard(()=>{
   if(!current||delta||!(current.out||current.border))return;
   if((stage>0||proof)&&!confirm('转单将替换当前页面的整改记录。请先导出需要保留的资料。继续吗？'))return;
   const c=selected,x=compare(c,index);
   const label=(c.live?'本机图片':'模拟表 YC-'+pad(c.n))+' / '+x.k+' · 原答 '+(codes[x.d[3]]||'待核')+'、'+(codes[x.q[3]]||'待核')+' · 尾号 '+c.D.tail+'、'+c.Q.tail;
   photo=null;calculate([{name:label,...x.r}]);tab('close');
 });
 const all=[];
 function table(){
  const f=$('filter').selectedIndex;
  view=all.filter(o=>[true,o.d[3]!==o.truth&&o.q[3]!==o.truth,o.truth==='外',o.truth==='边',o.result==='核',o.result!=='核'&&o.result!==o.truth][f]);
  page=Math.max(0,Math.min(page,Math.ceil(view.length/10)-1));
  $('prevPage').disabled=!page;$('nextPage').disabled=(page+1)*10>=view.length;
  put('count','共 '+view.length+' 行'+(view.length?'　·　第 '+(page+1)+' 页':''));
  html('matrix','<table><tr><th>表 / 行</th><th>模拟真值</th><th>DeepSeek</th><th>Qwen</th><th>复算</th><th>请求尾号</th></tr>'+view.slice(page*10,page*10+10).map(o=>'<tr><td>'+pad(o.n)+' / '+o.k+'</td><td>'+codes[o.truth]+'</td><td>'+(codes[o.d[3]]||'待核')+'</td><td>'+(codes[o.q[3]]||'待核')+'</td><td>'+codes[o.result]+'</td><td>'+esc(o.ref)+'</td></tr>').join('')+'</table>');
 }
 $('filter').onchange=()=>{page=0;table()};$('prevPage').onclick=()=>{page--;table()};$('nextPage').onclick=()=>{page++;table()};
 $('readCsv').onclick=()=>download('\ufeff表号,测点,公称,公差,实测,真值,DeepSeek,Qwen,独立复算,两家请求尾号\n'+view.map(o=>[pad(o.n),o.k,...o.line.slice(1,4),codes[o.truth],codes[o.d[3]],codes[o.q[3]],codes[o.result],o.ref].join(',')).join('\n'),'工单智检-测点对照.csv','text/csv');
 function evidence(){
  for(const c of pack.cases)c.truth.forEach((line,i)=>all.push({...compare(c,i),line,n:c.n,truth:line[4],ref:c.D.tail+' / '+c.Q.tail}));
  const a=pack.stats;
  const caught=all.filter(x=>x.truth==='外'&&x.d[3]==='内'&&x.q[3]==='内'&&x.result==='外').length;
  html('readMetrics',[['DeepSeek 标出超差',a.Dout,a.外],['Qwen 标出超差',a.Qout,a.外],['读数核对后复算',a.found,a.外],['缺项或分歧转人工',a.routed,a.N]].map(([s,v,k])=>'<div><small>'+s+'</small><b>'+v+' <span>/ '+k+'</span></b></div>').join(''));
  const tn=pack.cases.filter(c=>c.T).length;
  $('readMetrics').children[0].querySelector('small').textContent='DeepSeek 常规 · 检出';
  $('readMetrics').children[1].querySelector('small').textContent='Qwen 常规 · 检出';
  $('readMetrics').children[2].querySelector('small').textContent='两次读表后复算 · 检出';
  put('method','两模型各读同一张图片，程序只在抄录数字一致且完整时复算。两家都判区间内、复算发现超差的有 '+caught+' 行。单模型误报分别为 '+a.Dfp+'、'+a.Qfp+' 行。复算错误 '+a.off+' 行，转人工的记录另计。前 '+tn+' 张表另测深度思考，同样 '+(tn*8)+' 行四类判定中，DeepSeek 常规模式答对 '+a.Dcost+' 行，思考模式答对 '+a.Tcost+' 行。模拟表不代表车间真实识别率。');
  $('method').append(' 另测 25 张低清表，200 个测点中有 17 处缺项、3 处读数分歧，全部转人工。选取 YC-125 复现公差争议。');
  table();
 }
 $('imageService').hidden=!host;
 $('runScan').onclick=guard(async()=>{
   const file=$('scanFile').files[0];if(!$('authorise').checked||!file||file.size>350000||!$('scanKey').value)throw Error('请提供不超过 350 KB 的清晰表格、口令和授权。');
   $('authorise').checked=false;$('runScan').disabled=true;put('scanResult','正在请求两份独立读数…');
   try{
    const image=await new Promise((ok,no)=>{const f=new FileReader();f.onload=()=>ok(f.result);f.onerror=no;f.readAsDataURL(file)});
    const resp=await fetch('/studio-api/scan',{method:'POST',headers:{'Content-Type':'application/json','X-Role-Key':$('scanKey').value},body:JSON.stringify({image,consent:true})});
    const r=await resp.json();if(!resp.ok)throw Error(r.error);
    live={...r,live:true,image};if(!$('book').querySelector('[value="new"]'))$('book').add(new Option('本机新表','new'));
    choose(live,0);put('scanResult','已读取，请逐行确认。');tab('reader');
   }catch(e){put('scanResult','未取得双份回执。'+e.message)}finally{$('runScan').disabled=false;$('scanKey').value=''}
 });
 async function init(){
  pack=await (await fetch('readings.json')).json();
  html('book',pack.gallery.map(n=>'<option value="'+n+'">YC-'+pad(n)+'　'+['原版','倾斜','低分辨率','换列','灰度'][n%5]+'</option>').join(''));
  $('book').add(new Option('YC-125　读数分歧','125'),1);
  evidence();choose(pack.cases[9],1);$('readPanel').hidden=false;$('readingStatus').hidden=true;
  if(pack.surface){
   for(const p of pack.photos)if(p.image)edge.examples[p.id]={data:p.image};
   $('challengers').hidden=false;
   put('surfaceText',pack.surface);$('surfaceStudy').hidden=false;
   window.renderSurface=o=>{
    const pair=o.known&&pack.photos.find(x=>x.id===o.name);
    $('surfaceVotes').hidden=!pair;
    if(!pair)return;
    const labels={有:'提示裂纹',无:'未见裂纹',疑:'无法判断'};
    html('surfaceVotes','<small>主站回放 · 右机位固定裁剪</small><div class="modelrow">'+['D','Q'].map(k=>'<div class="readOpinion"><b>'+name(k)+'</b>'+labels[pair[k].out.label]+'<br><small>尾号 '+esc(pair[k].tail)+'</small></div>').join('')+'</div><details><summary>核对两份观察依据</summary><p>'+esc(pair.D.out.fact)+'</p><p>'+esc(pair.Q.out.fact)+'</p></details>');
   };
   if(pic)window.renderSurface(pic);
  }
 }
 init().catch(()=>{put('readingStatus','未能加载回执。请刷新网页或切换到「工单复核」进行本地计算。')});
})();

