'use strict';
const $=s=>document.getElementById(s),put=(k,s)=>$(k).textContent=s,html=(k,s)=>$(k).innerHTML=s;
const host=['localhost','127.0.0.1'].includes(location.hostname)&&location.pathname.startsWith('/studio/');
const labels=['外径超差，模型为什么没发现？','换个工位，还能相信同一个阈值吗？','每一项处置，都要能追溯到证据','先看失败样本，再看汇总结果','每月能省多少时间？'];
const roles=['检验员','工艺工程师','质量主管'],phases=['草稿','待工艺复核','待主管审核','已归档 · 演示'];
const steps=['责任团队','问题描述','临时遏制','原因假设','纠正措施','复检验证','预防再发','结案条件'];
let seq=0,met=null;let rows=[],focus,photo=null,pic=null,stage=0,historyLog=[],kb=[],events=[],proof='',localAdvice='',stamp='',study=[],logs=[],active=null,cal=null,sample=false,liveTrace;
const tell=t=>{put('tip',t);if(t){$('tip').scrollIntoView({block:'nearest'})}},guard=f=>async e=>{try{tell('');await f(e)}catch(err){tell('操作未完成。'+err.message)}};
function tab(id){
 if(id==='order'&&photo){if(stage&&!confirm('切换将替换当前图像工单，已导出记录吗？'))return;photo=null;preset('sample');return}if(id==='close'&&!rows.length&&!photo){calculate();if(!rows.length)return}
 document.querySelectorAll('section').forEach(s=>s.hidden=s.id!==id);
 document.querySelectorAll('nav button').forEach((b,i)=>{b.classList.toggle('on',id===b.dataset.tab);if(b.classList.contains('on'))put('title',i?labels[i-1]:'两家模型都说在范围内，为什么还要复测？')});
 put('tag',id==='order'?'YC-045　/　轴套精加工　·　模拟工单':id==='photo'?'GX433724　/　背光钣金　·　局部复核':id==='close'?(photo?'图像异常':'尺寸异常')+'　/　模拟处置':id==='test'?'验证中心　/　公开数据与合成工单':'试用设计　/　未计入实测收益');
 $('goLive').hidden=id==='capture';if(id==='capture'){put('tag','盐城汽配　/　首件检验　·　图片仅在本机处理');put('title','上传一张新表，现场核对读数')}
 if(id==='test')put('title','两家都读错时，怎么发现问题？');
 if(id==='reader'){put('tag','精加工首检　/　检测表图像复核');window.showReading?.()}
 if(id==='lab')window.caseOpen();
 if(id==='close')renderReport();
 if(id==='photo'&&!pic)loadPic('P003').catch(e=>tell(e.message));
 window.scrollTo(0,0);
}
function clearCase(){
 resetRound();
 $('instrument').value='';$('repeatValue').value='';put('repeatResult','');
 stage=0;historyLog=[];proof='';localAdvice='';photo=null;stamp='';$('proof').value='';$('role').selectedIndex=0;put('advice','');$('owner').value='精加工工艺组';
}
function inputReset(){
 clearCase();$('dims').hidden=false;rows=[];put('pill','待复算');html('decision','<b>先核对上限与实测值</b>点击「独立复算」查看两种判断的差异。');
 $('meter').hidden=true;put('range','');put('rows','');put('explain','复算按百万分之一毫米的整数进行。严格超界标为超差，边界值转复测。系统不自动放行。');
 sample=$('nom').value==='20.00'&&$('tol').value==='0.05'&&$('actual').value==='20.08';$('initial').hidden=!sample;
}
function calculate(list){
 clearCase();rows=list||[{name:'外径',...QC.check($('nom').value,$('tol').value,$('actual').value)}];if(list)sample=false;$('dims').hidden=!!list;
 $('initial').hidden=!sample;focus=rows.slice().sort((a,b)=>Number(b.delta)-Number(a.delta)||Number(b.border)-Number(a.border))[0];
 let f=focus;if(list){document.querySelectorAll('#order .choices button').forEach(b=>b.classList.remove('sel'))}put('pill',QC.review(rows,false));$('meter').hidden=false;
 html('decision','<b>'+esc(f.kind)+(f.out?' '+f.delta+' mm':'')+'</b>'+esc(f.name)+'　实测 '+f.value+' mm　·　允许区间 '+f.lo+' 至 '+f.hi+' mm');
 const pos=50+25*f.ratio;$('needle').style.left=Math.max(6,Math.min(94,pos))+'%';
 $('needle').firstElementChild.textContent=(pos<6?'← ':'')+f.value+(pos>94?' →':'');html('range','<span>'+f.lo+'</span><span>'+f.hi+'</span>');
 put('explain',sample?'原答解释与尺寸表冲突。20.08 − 20.05 = 0.03 mm。保留原始读数，交由检验员用校准量具复测。':list?'共 '+rows.length+' 个测点，超差 '+rows.filter(r=>r.out).length+' 个，边界 '+rows.filter(r=>r.border).length+' 个。上图优先显示偏差最大的读数。':'本次为本地复算，未调用主站。任何判定均须人工确认，超出图幅的点用箭头表示。');
 html('rows',list?'<table><tr><th>测点</th><th>实测</th><th>结果</th></tr>'+rows.map(r=>'<tr><td>'+esc(r.name)+'</td><td>'+r.value+'</td><td>'+r.kind+' '+r.delta+'</td></tr>').join('')+'</table>':'');
}
function preset(id){photo=null;tab('order');['nom','tol','actual'].forEach((k,i)=>$(k).value=['20.00','0.05',({sample:'20.08',boundary:'20.05',within:'20.01'})[id]][i]);
 document.querySelectorAll('#order .choices button').forEach(b=>b.classList.toggle('sel',b.id===id));inputReset();calculate()}
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=guard(()=>tab(b.dataset.tab)));
for(const id of ['sample','boundary','within'])$(id).onclick=guard(()=>preset(id));
$('dims').oninput=()=>{inputReset();document.querySelectorAll('#order .choices button').forEach(b=>b.classList.remove('sel'))};
$('reset').onclick=()=>location.reload();$('calc').onclick=guard(()=>calculate());$('draft').onclick=guard(()=>{if(!rows.length||photo)calculate();tab('close')});
$('sheet').onchange=guard(async e=>{let f=e.target.files[0];e.target.value='';if(f){inputReset();calculate(QC.batch(await readTable(f)))}});
let pending=0;
async function analyse(src,name,known){
 let im=new Image();im.src=src;await im.decode();
 if(im.width*im.height>16000000)throw Error('图片像素过大');
 let canvas=document.createElement('canvas');canvas.width=1100;canvas.height=250;let c=canvas.getContext('2d');
 let ok=im.width===1100&&im.height===250;
 let r=Math.min(1100/im.width,250/im.height),w=r*im.width,h=r*im.height;
 c.drawImage(im,(1100-w)/2,(250-h)/2,w,h);
 let rgba=c.getImageData(0,0,1100,250).data,g=new Uint8Array(275000);
 for(let i=0;i<g.length;i++)g[i]=Math.round((rgba[i*4]*299+rgba[i*4+1]*587+rgba[i*4+2]*114)/1000);
 let a=QC.scan(g,edge);
 if(!ok){let max=-1;
 for(let y=9;y<241;y+=4)for(let x=12;x<1088;x+=4){
 if(x<(1100-w)/2+12||x>(1100+w)/2-12||y<(250-h)/2+9||y>(250+h)/2-9)continue;
 let k=y*1100+x,d=Math.abs(2*g[k]-g[k-8]-g[k+8])+Math.abs(2*g[k]-g[k-8800]-g[k+8800]);
 if(d>max){max=d;a.x=x;a.y=y}
 }}
 return {name,known,ok,canvas,...a};
}
function showPic(o){
 pic=o;let {x,y}=o,c=$('canvas').getContext('2d'),z=$('zoom').getContext('2d');c.clearRect(0,0,1100,250);c.drawImage(o.canvas,0,0);
 c.lineWidth=4;c.strokeStyle='#ff633a';c.strokeRect(x-42,y-19,84,38);
 z.fillStyle='#0d1520';z.fillRect(0,0,680,155);z.drawImage(o.canvas,Math.min(760,Math.max(0,x-170)),Math.min(172,Math.max(0,y-39)),340,78,0,0,680,155);
 let state=!o.known?'新工位 · 转人工':o.warn?'分布偏移 · 转人工':o.signal?'疑似裂纹 · 复核':o.disagree?'信号分歧 · 复核':'未见强亮带 · 复核';
 o.state=state;
 if(window.renderSurface)window.renderSurface(o);
 html('visual','<b>'+state+'</b><p>'+esc(o.name)+'</p>'+(o.ok?'<div class="line">亮带强度　'+o.light.toFixed(4)+'　/　参考线 0.0640</div><div class="line">树模型排序分　'+o.score.toFixed(3)+'　/　'+edge.threshold+'<br>分布距离　'+o.drift.toFixed(2)+'　/　'+edge.limit.toFixed(2)+'</div>':'<p>画幅不匹配。仅标出局部高对比位置，停用专用阈值。</p>')+
 '<p>'+(o.known?({P252:'已知正常件触发亮带误报，请保留人工复核。',P003:'公开标注为裂纹。两份主站记录可展开核对。',P044:'公开标注为裂纹。DeepSeek 存疑，Qwen 提示裂纹。',P153:'公开标注为裂纹。Qwen 漏判，DeepSeek 提示裂纹。'}[o.name]||'正常对照。树模型与局部亮带可能给出相反提示。'):'输入来自未知工位，即使尺寸相同也不作自动分类。')+'</p>'+(cal!==null&&o.ok?'<p>试算校准线 '+cal.toFixed(4)+'，当前亮带'+(o.light>=cal?'达到':'低于')+'该值。</p>':'')+'<small>树模型只作对照，非缺陷概率。亮带法含看过测试样本后的改进。仅适用固定视角。</small>');
}
async function loadPic(id){let turn=++pending;let v=await analyse('data:image/png;base64,'+edge.examples[id].data,id,true);if(turn===pending)showPic(v)}
document.querySelectorAll('[data-pic]').forEach(b=>b.onclick=guard(()=>loadPic(b.dataset.pic)));
async function readPhotos(e,ref){
 let turn=++pending,files=[...e.target.files];e.target.value='';if(files.length>8||files.length<(ref?3:1)||files.some(f=>f.size>5e6||!['image/png','image/jpeg'].includes(f.type)))throw Error('每张不超过 5 MB，请检查格式与数量');
 let images=[];
 for(const f of files){let src=URL.createObjectURL(f);try{images.push(await analyse(src,f.name,false))}finally{URL.revokeObjectURL(src)}}
 if(turn!==pending)return;
 if(ref){if(images.some(x=>!x.ok))throw Error('参考拼图必须是 1100 × 250 像素');cal=Math.max(...images.map(x=>x.light))+1/255;put('adapt','已加载 '+images.length+' 张，试算线 '+cal.toFixed(4)+'。未验证召回率。');if(pic)showPic(pic)}
 else{$('piclist').replaceChildren();for(const o of images){let b=document.createElement('button');b.textContent=o.name+' · 转人工';b.onclick=()=>showPic(o);$('piclist').append(b)}showPic(images[0])}
}
$('pictures').onchange=guard(e=>readPhotos(e,false));$('refs').onchange=guard(e=>readPhotos(e,true));
$('addpic').onclick=guard(()=>{if(!pic)throw Error('请先选择图片');clearCase();photo={name:pic.name,state:pic.state,known:pic.known,x:pic.x,y:pic.y};rows=[];sample=false;$('owner').value='冲压工艺组';tab('close')});
function facts(){return photo?photo.name+' · '+photo.state+'。预览图候选位置 ('+photo.x+', '+photo.y+')，需对照原件。':rows.length+' 个测点，超差 '+rows.filter(r=>r.out).length+' 个，边界 '+rows.filter(r=>r.border).length+' 个。'+focus.name+' 实测 '+focus.value+' mm，允许 '+focus.lo+' 至 '+focus.hi+' mm，'+focus.kind+(focus.out?' '+focus.delta+' mm':'')+'。'}
function lines(){
 if(!photo&&focus?.flow5){
   const v=focus.flow5.draft.slice();
   v[0]=$('owner').value+'牵头。'+v[0];
   v[1]=facts();if(proof)v[5]=proof+(met?gaugeNote(met):'');
   v[7]=stage===3?'已模拟归档，无生产放行效力。':'仍待人工复核。'+v[7];
   return v;
 }
 let problem=photo?'核查光照、表面反射与真实缺陷，原因待定。':'核查量具零点、工件温度与刀具磨损，原因待定。';
 return [$('owner').value+'牵头，质量人员复核。',facts(),'标识并暂缓流转，确认同批范围。',problem,photo?'改变照明角度复拍，检查同一部位。':'换校准量具复测，核对定位面和加工记录。',proof?(proof+(met?gaugeNote(met):'')):'待补充复测记录、方法及依据。',photo?'固化工位参考样张和光照检查。':'建立首件和换刀后的复测清单。',stage===3?'模拟归档，保留证据。无生产放行效力。':'主管核对证据与效果后才可归档。'];
}
const built=['S04 · 轴套外径超差，换量具复测并核对零点。','S07 · 轴套温升，回温后复测，记录温度。','S06 · 冲压钣金透光裂纹，复测加强筋与材料批次。'];
function refs(){return QC.reference((photo?'冲压钣金表面裂纹 ':'轴套精加工外径尺寸偏差 ')+facts(),built.concat(kb)).map(x=>(x[0]<3?'模拟 ':'导入 L'+(x[0]-2)+' ')+x[1])}
function isReadOrder(){return !photo&&rows.length===1&&!!focus}
function repeatResult(){
 const v=$('repeatValue').value.trim();
 if(!/^\d{1,6}(\.\d{1,6})?$/.test(v))return '';
 const x=Number(v);
 return x<+focus.lo||x>+focus.hi?'仍然超差，继续隔离':x===+focus.lo||x===+focus.hi?'触及边界，继续复测':'复测在区间内，待主管确认';
}
$('repeatValue').oninput=()=>put('repeatResult',repeatResult()||'请输入有效的复测值');
function renderReport(){
 $('repeatCheck').hidden=!(isReadOrder()&&stage===1);
 const extended=stage===2&&isReadOrder()&&blocked();$('rework').hidden=stage!==2;
 put('phase',phases[stage]);html('report',lines().map((l,i)=>'<div class="line"><b>D'+(i+1)+' '+steps[i]+'</b><span>'+esc(l)+'</span></div>').join('')+'<p class="tiny">'+esc(sourceNote())+'</p>');
 html('matches',refs().map(x=>'<div class="line">'+esc(x)+'</div>').join('')+'<small>相似材料供核查，不能证明根因。</small>');
 $('owner').disabled=stage>=2;$('proof').disabled=stage!==1;
 put('transition',['提交异常','送主管审核','确认模拟归档','已归档'][stage]);$('transition').disabled=stage===3;
 if(stage===2&&isReadOrder())put('phase',extended?'待退回 · '+risk(proof.match(/复测 ([0-9.]+) mm/)?.[1],met):'待主管审核');
 if(extended){put('transition','保留隔离记录，禁止结案');$('transition').disabled=true}
 html('trail',historyLog.map((x,i)=>'<p><b>'+String(i+1).padStart(2,'0')+'　'+esc(x.role)+'</b><br>'+esc(x.text)+'</p>').join(''));
 $('localAuth').hidden=!host;
}
function sourceNote(){if(!photo&&focus?.flow5)return (focus.flow5.sample?'主站回放':'本机分析')+' · 回执尾号 '+focus.flow5.trace+' · 模型意见待核 '+focus.flow5.reason;return (photo?'图像候选定位，原图未上传。':sample?'D02 尾号 92c8fd。R03 主站 8D 回执 73c942 可在验证页核对。':'输入来自当前尺寸记录。')+'本页由规则起草，须人工复核。'}
function allLines(){return ['工单智检　/　8D 复核报告　·　'+phases[stage],sourceNote(),...lines().map((l,i)=>'D'+(i+1)+' '+steps[i]+'　'+l),'参考材料（仅供复核）',...refs(),localAdvice,...historyLog.map(x=>x.time+' '+x.role+' '+x.text),'本演示报告不能用于生产放行。']}
$('owner').onchange=renderReport;
$('knowledge').onchange=guard(async e=>{let f=e.target.files[0];if(!f||f.size>150000)throw Error('知识库上限 150 KB');if(stage>=2)throw Error('已送审，不能修改引用');kb=(await f.text()).split(/\r?\n/).map(x=>x.trim().slice(0,200)).filter(Boolean).slice(0,500);renderReport();tell('已在本页加载 '+kb.length+' 条资料。')});
$('word').onclick=()=>word(allLines());$('print').onclick=()=>window.print();$('export').onclick=()=>download(JSON.stringify({rows,photo,historyLog,report:allLines()},null,2),'工单记录.json');

async function rpc(verb,data={}){
 if(!host)throw Error('仅本机服务支持');
 let res=await fetch('/studio-api/'+verb,{method:'POST',headers:{'Content-Type':'application/json','X-Role-Key':$('secret').value},body:JSON.stringify({ticket:$('ticket').value,...data})});
 let body=await res.json();if(!res.ok)throw Error(body.error||'请求失败');return body;
}
function useState(b){
 if(b.data){let v=b.data;rows=v.rows;focus=v.focus;sample=v.sample;photo=v.photo;proof=v.proof;stage=b.phase??b.version;seq=b.version;met=b.gauge||null;historyLog=b.trail;stamp=b.ticket;clearGauge();if(stage<3)$('role').selectedIndex=stage;$('owner').value=v.owner;$('proof').value=proof;kb=v.kb||[];renderReport()}
}
$('load').onclick=guard(async()=>{useState(await rpc('read'));tell('已读取本机工单。')});
$('ask').onclick=guard(async()=>{if(photo||rows.length!==1||stage===3)throw Error('仅支持未归档的单条尺寸复核。');let b=await rpc('assist',{measure:[focus.lo,focus.hi,focus.value]});localAdvice='主站建议（待核） '+b.hint+' · '+b.tail;put('advice',localAdvice)});
$('transition').onclick=guard(async()=>{
 if(stage>=3)return;
 let role=$('role').value,owner=$('owner').value.trim(),note=$('proof').value.trim();
 if(role!==roles[stage])throw Error('请由'+roles[stage]+'处理本步骤');
 if(!owner)throw Error('请填写责任岗位');
 if(stage===1&&note.length<8)throw Error('缺少有效复检记录，请至少填写 8 个字符');
 if(stage===1&&isReadOrder()){
   const code=$('instrument').value.trim(),r=repeatResult();
   if(!/^[A-Za-z0-9][A-Za-z0-9._-]{1,23}$/.test(code)||!r)throw Error('请填写量具编号及复测值');
   met=getGauge();
   note='量具 '+code+' / 复测 '+$('repeatValue').value.trim()+' mm，'+r+'。'+note;
 }
 if(stage===2&&isReadOrder()&&blocked())throw Error('仍需隔离或复测，不能结案');
 let action={time:new Date().toISOString(),role,text:stage===1?'补充证据 · '+note+(isReadOrder()?gaugeNote(met):''):phases[stage+1]};
 if(host&&($('secret').value||stamp)){
  if(stamp&&stamp!==$('ticket').value)throw Error('协作编号变更，请重新载入');
  let b=await rpc('step',{version:seq,gauge:met,data:{owner,rows,focus:photo?null:focus,photo,sample,kb,proof:stage===1?note:proof}});useState(b)
 }else{if(stage===1)proof=note;stage++;seq++;historyLog.push(action);renderReport()}
 if(stage<3)$('role').selectedIndex=stage;tell('已进入「'+phases[stage]+'」。'+(stamp?'进度已写入本机协作库。':'网页角色仅作流程模拟。'))
});
function chart(){
 let [a,b,t]= $('station').selectedIndex?[14,28,215]:[24,30,143];
 html('bars',[a,b].map((v,i)=>'<div>'+(i?'模型排序':'振幅基线')+'　<b>'+v+' / 35</b><div class="barplot"><div style="width:'+v*100/35+'%;background:'+(i?'#b41428':'#60758a')+'"></div></div></div>').join('')+'<small>优先查看 '+t+' 条。模型队列内正常 '+(t-b)+' 条，队列外仍有 '+(35-b)+' 条异常。</small>')
}
$('station').onchange=chart;chart();
function clearGauge(){
 for(let k of ['resolution','uncert','instrument','repeatValue','why'])$(k).value='';
 $('calStatus').selectedIndex=0;$('gType').selectedIndex=0;put('repeatResult','');
}
function resetRound(){seq=0;met=null;clearGauge()}
function getGauge(){
 let g={type:$('gType').value,cal:$('calStatus').value,res:$('resolution').value.trim(),u:$('uncert').value.trim()};
 if(![g.res,g.u].every(x=>/^[0-9]{1,4}([.][0-9]{1,3})?$/.test(x)&&+x>0))throw Error('请核对分辨力和扩展不确定度，单位 μm');
 return g;
}
function gaugeNote(g){return ' · '+g.type+'，分辨力 '+g.res+' μm，U '+g.u+' μm，校准'+g.cal}
function risk(v,g){
 if(!g||g.cal!=='有效')return '校准未确认';
 const scaled=x=>Math.round(Number(x)*1e6),r=Math.round(g.res*1000),u=Math.round(g.u*1000);
 const x=scaled(v),l=scaled(focus.lo),h=scaled(focus.hi);
 if(x%r!==0||r>h-l)return '分辨力与读数不匹配';
 if(x<=l||x>=h)return '在限值上或超出限值';
 return Math.min(x-l,h-x)<=u?'不确定度区间触及限值':'';
}
function blocked(){
 const m=proof.match(/复测 ([0-9.]+) mm/);return !m||!!risk(m[1],met);
}
function previewGauge(){
 try{if(!repeatResult())throw Error();const issue=risk($('repeatValue').value,getGauge());put('repeatResult',issue?issue+'，保持隔离，请再测。':'复测在保护带内侧，待主管核对。')}
 catch{put('repeatResult','请补全量具信息和读数。')}
}
$('repeatCheck').oninput=previewGauge;
$('exampleGauge').onclick=()=>{
 $('instrument').value='G-012';$('resolution').value='1';$('uncert').value='2';$('calStatus').value='有效';$('gType').selectedIndex=0;
 const second=historyLog.some(x=>x.text.includes('退回复测'));
 $('repeatValue').value=second?((+focus.lo + +focus.hi)/2).toFixed(3):focus.value;
 $('proof').value=second?'模拟 · 调整后复测，已核对同批隔离状态':'模拟 · 换用千分尺复测，原批次继续隔离';previewGauge()
};
$('backTo').onclick=guard(async()=>{
 const reason=$('why').value.trim();
 if(stage!==2||$('role').selectedIndex!==2||reason.length<4)throw Error('请主管输入至少四个字的退回原因');
 if(host&&stamp){
  if(stamp!==$('ticket').value)throw Error('先重新读取协作进度');
  useState(await rpc('return',{version:seq,reason}));
 }else{historyLog.push({time:new Date().toISOString(),role:roles[2],text:'退回复测 · '+reason});stage=1;seq++;met=null;proof='';clearGauge();$('proof').value='';renderReport()}
 $('role').selectedIndex=1;tell('已退回工艺工程师，前次复测和退回理由保留在工单中。')
});
function economy(){
 const a=Array.from($('inputs').querySelectorAll('input'),i=>i.valueAsNumber);
 const fee=a[0]*a[3]/100*0.1977434/72;
 const [qty,minutes,wage,rate,fixed,setup]=a;
 let result=QC.roi(qty,minutes,wage,rate,fixed+fee,setup);
 const need=wage*qty*rate?((fixed+fee+setup/12)*6000/(wage*qty*rate)).toFixed(2):null;
 put('balance','每月模型费估计 '+fee.toFixed(2)+' 元。'+(need?'若要 12 个月收回部署费，每张采用的工单约需净省 '+need+' 分钟。':'当前输入无法回本。'));
 html('economy','<b>每月净值 ¥ '+result.net.toFixed(2)+'</b>假设节约 '+result.hours.toFixed(1)+' 小时。'+(result.months===null?'当前情景无法回本。':'静态回收期 '+result.months.toFixed(1)+' 个月。'));
}
html('inputs',['月工单量','节省分钟 / 单','时薪（元）','采用率 %','月成本（元）','部署费（元）'].map((n,i)=>'<label>'+n+'<input type="number" min="0" step="any" value="'+[300,4,60,70,300,3000][i]+'"></label>').join(''));
$('inputs').oninput=guard(()=>{put('economy','');put('balance','');economy()});economy();
function record(v){
 if(!active)return;
 const e=active,ms=Math.round(performance.now()-e.start);active=null;
 logs.push({user:e.user,id:e.x.case,arm:e.arm,choice:v,truth:e.x.truth,ms,interrupted:e.hidden,correct:v===e.x.truth});
 $('start').disabled=false;put('exercise','本单真值为「'+e.x.truth+'」，用时 '+(ms/1000).toFixed(2)+' 秒。');put('timing',logs.length+' 条本页记录。中断和错误均会保留。');
}
document.addEventListener('visibilitychange',()=>{if(active&&document.hidden)active.hidden=true});
$('start').onclick=guard(()=>{
 if(!study.length)throw Error('样例库尚未加载');
 let user=$('operator').value,i=$('operator').selectedIndex,j=logs.filter(r=>r.user===user).length;
 if(j>=100)throw Error('此参与者已完成 100 单');
 let idx=(j+31*i)%100,x=study[idx],arm=['人工','模型回放','工单智检'][(i+idx)%3];
 html('exercise','<b>'+arm+'　'+(j+1)+' / 100</b><p>'+esc(x.note)+'</p><p>'+esc(arm==='人工'?'请独立判断':arm==='模型回放'?x.kind+' · '+x.evidence:x.calc)+'</p>');
 for(const v of ['超差','边界','区间内']){let b=document.createElement('button');b.textContent=v;b.onclick=()=>record(v);$('exercise').append(b)}
 active={x,arm,user,start:performance.now(),hidden:false};$('start').disabled=true;
});
$('log').onclick=()=>download(JSON.stringify(logs,null,2),'本机参与者未签认记录.json');
async function loadData(){
 const r=await fetch('checks.json'),data=await r.json();liveTrace=data.report;
 html('traces',[...data.records,data.report.trace].map((x,i)=>'<div class="line"><b>'+['T01 文字','V02 图文','R03 报告'][i]+'</b> HTTP '+x.http+' · '+x.usage.total_tokens+' tokens · '+esc(x.request_id)+'</div>').join('')+'<details><summary>查看 8D 原答与复算证据</summary><p>'+esc(liveTrace.data.D2)+'</p><p>'+esc(liveTrace.data.test1)+'。'+esc(liveTrace.data.test2)+'</p></details>');
 study=await (await fetch('study.json')).json();
}
if(host)put('mode','本机版 · 支持口令协作');
preset('sample');tab('reader');
if(new URLSearchParams(location.search).get('handoff')==='5'){
 try{
  const input=JSON.parse(sessionStorage.getItem('qcFlow5'));
  const {row,draft,trace,sample:play,reason}=input;
  if(!Array.isArray(draft)||draft.length!==8||!draft.every(s=>typeof s==='string'&&s.length<=390)||typeof trace!=='string'||typeof reason!=='string'||!row||typeof row.name!=='string')throw Error();
  if(![row.lo,row.hi,row.value].every(s=>typeof s==='string'&&/^[0-9]{1,4}[.][0-9]{3}$/.test(s)))throw Error();
  const [l,h,x]=[row.lo,row.hi,row.value].map(s=>Math.round(+s*1000));
  if(!(l>0&&h>l&&x>0&&(x<=l||x>=h)))throw Error();
  const delta=Math.max(0,l-x,x-h);
  calculate([{name:row.name,lo:row.lo,hi:row.hi,value:row.value,kind:x>h?'超上限':x<l?'低于下限':'边界复测',ratio:(2*x-l-h)/(h-l),out:!!delta,border:!delta,delta:(delta/1000).toFixed(3),flow5:{draft,trace,sample:!!play,reason}}]);
  $('ticket').value='QC-'+Date.now().toString(36);tab('close');sessionStorage.removeItem('qcFlow5');history.replaceState(null,'',location.pathname);
  tell('已带入选中测点、审核意见和待核草稿。请检验员核对原图后提交。');
 }catch{tell('交接资料不完整，请返回协作分析重新选择。')}
}
loadData().catch(()=>tell('验证记录加载失败。请从在线页或本机服务打开，尺寸复算仍可用。'));



