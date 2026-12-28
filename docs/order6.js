'use strict';
(()=>{
const $=id=>document.getElementById(id),put=(id,v)=>$(id).textContent=v,html=(id,v)=>$(id).innerHTML=v,e=esc,P=Panel6;
const box=v=>'<div class="note6">'+e(v)+'</div>',unit=(k,v)=>'<div class="unit"><b>'+e(k)+'</b><div>'+e(v)+'</div></div>';
const kpis=items=>'<div class="kpis">'+items.map(([k,v])=>'<div>'+e(k)+'<b>'+e(v)+'</b></div>').join('')+'</div>';
const status=s=>put('notice6',s),err=x=>status(x.message||'请检查输入');
const local=['localhost','127.0.0.1'].includes(location.hostname)&&location.port==='5191'&&location.pathname.startsWith('/studio/');
const get=async f=>{let r=await fetch(f,{signal:AbortSignal.timeout(25000)});if(!r.ok)throw Error('未能加载 '+f);return r.json()};
const labels={H:'超上限',L:'低于下限',B:'边界复测',N:'区间内','?':'待补拍'};
const names=['检验','追因','8D 草稿','审核','复测'];
let shelf=[],samples=[],job={},mode='',events=[],checks=[],history=[],selected=0,current=0,working=false,version=0,archived=false,start=0;
const getEvent=k=>events.findLast(x=>x.step===k),traces=()=>events.flatMap(t=>t.traces||[]);
const alertRows=()=>checks.filter(t=>t.code!=='N').sort((x,y)=>y.delta-x.delta);
const result=()=>getEvent('ready')?.result;
function menu(n){
 ['lot','vision','results6','risk6'].forEach((id,i)=>{$(id).hidden=i!==n;$('a'+i).classList.toggle('selected',i===n)});
 if(n===1&&!net)loadPhoto();if(n===2)study();
}
for(let n=0;n<4;n++)$('a'+n).onclick=()=>menu(n);
function fromSample(i){
 if(working||!samples.length)return;
 current=i%samples.length;$('case6').value=String(current);$('key6').value='';const s=samples[current];job=s.input;events=s.events;mode='主站回放 · 合成工单';start=performance.now();
 $('form6').hidden=true;reset();status(getEvent('hold')?.error||'');draw(0)
}
function reset(){history=[];archived=false;selected=0;checks=P.calc(job.rows||[])}
function makeLocal(o){
 const v=P.calc(o.rows),ids=v.filter(x=>x.code!=='N'),found=P.find(o.station+' '+o.note+' '+ids.map(t=>labels[t.code]).join(' '),shelf);
 const mixed=ids.some(t=>t.code==='H')&&ids.some(t=>t.code==='L');
 let plan=ids.map(t=>[t.id,t.code==='B'?'接近量具分辨力，需检查不确定度。':t.code==='H'?'核对刀补生效时点及温度影响。':'排查测头零位或装夹偏移。',t.code==='B'?'独立复测并核查边界判定规则。':'另用已校准量具复测同件，对比原始读数。']);
 let common=mixed?'同一固定偏移难以单独解释一高一低。先分开检查，再按装夹、量具与时间交叉核对。':'工序相同仍可能有不同成因。对照同件复测、批次和量具记录。';
 let counter='换量具后若偏差方向仍相反，应重新核查工序差异。';
 if(!v.length){common='现场描述待核。'+(found[0]?.check||'先复核原始记录并取得同批对照。');counter='若对照无法复现现象，保留疑问并重新取证。'}
 const draft=['检验员核实事实，工程师验证原因，主管复核。',v.length?'需核查行 '+ids.map(t=>t.id).join('、')+'。详见原始数据。':'仅有现场描述，未核实。','建议确认影响范围并暂缓流转。',common,found[0]?.check||'核实原因后拟订纠正措施。','复核记录尚未提交，不能声称验证完成。','建议将复核要点写入下批首检清单。','尚未批准，须由质量主管复核。'];
 let out=[{step:'compute',rows:o.rows,decision:v}];
 if(!ids.length&&v.length)return [...out,{step:'hold',error:'没有超差或边界点，请核对原表。'}];
 const z={codes:v.map(x=>x.code),delta:v.map(x=>x.delta),tests:plan,common,counter,draft};
 return [...out,{step:'inspect',missing:'独立复核记录和对照证据',check:found[0]?.check||'请补充原始记录。',refs:Object.fromEntries(found.map(x=>[x.id,x.check]))},{step:'engineer',tests:plan,common,counter},{step:'writer',draft},{step:'review',block:[],flags:[],reason:'规则已核对测点覆盖和草稿段数，尚未经过独立模型审查。'},{step:'ready',result:z}];
}
function logView(){
 const tr=traces();$('receipts').querySelector('summary').textContent=mode+'　·　'+tr.length+' 条模型回执　·　'+tr.reduce((s,x)=>s+(x.tokens||0),0).toLocaleString()+' 词元　 /　查看与下载处理记录';
 put('events6',JSON.stringify({mode,job,events,history},null,2))
}
function draw(i=selected){
 const items=alertRows(),has=result()&&P.audit(job.rows,result())&&!getEvent('hold'),fields=['inspect','engineer','writer','review'];
 selected=i;let x=getEvent(fields[i]);const tr=traces(),tag=mode.includes('回放')?(samples[current].serial||'QC-'+String(samples[current].id+1).padStart(3,'0')):'新单';
 put('tag',tag+'　 /　 '+job.station+'　 /　 '+mode);
 put('headline',tag==='S1206'?'两次读表后，哪两行超过上限？':tag==='QC-052'?(getEvent('incomplete')?'补写后，四个待核行是否都覆盖了？':'少一行取证计划，为什么不能交接？'):mode.includes('回放')&&current===0?'一张表，两种偏差，能归为同一原因吗？':job.rows.length?'逐行复算，逐项补证':'没有尺寸记录，先核实现场描述');
 $('doc6').disabled=!has||working;$('case6').disabled=working;$('edit6').disabled=working;$('reset6').disabled=working;
 const rows=job.rows||[],mixed=items.some(x=>x.code==='H')&&items.some(x=>x.code==='L');
 let left='<div class="row6"><h2>原始记录</h2><span class="tag6">'+e(job.station)+'</span></div>'+e(job.note);
 if(rows.length){
 left+=kpis([['超出公差',items.filter(r=>['H','L'].includes(r.code)).length+' 行'],['边界复测',items.filter(r=>r.code==='B').length+' 行'],['待核项目',items.length+' 项']])+
 '<div class="scroll6"><table><thead><tr><th>行</th><th>下限</th><th>上限</th><th>实测</th><th>复算结果</th></tr></thead><tbody>'+checks.map((r,j)=>'<tr class="'+(['L','H','?'].includes(r.code)?'mark6':'')+'"><td>'+String(j+1).padStart(2,'0')+'</td>'+(rows[j]||['—','—','—']).map(n=>'<td>'+e(n)+'</td>').join('')+'<td>'+labels[r.code]+(r.delta?' '+r.delta+' μm':'')+'</td></tr>').join('')+'</tbody></table></div><div class="sub6">尺寸单位为毫米。边界单列，按超差幅度安排复核顺序。</div>';
 if(items.length)left+=box('优先复核　'+items.map(t=>'第 '+t.id+' 行').join('　→　'));
 }
 if(tag==='S1206')left+='<details><summary>核对 S1206 原表与列序 · HXLN</summary><img style="width:100%" src="input5.jpg" alt="S1206 合成工单，上限、实测、下限、公称"></details>'+box('6 次主站调用，共 51.57 秒。用时含传输和解析。');
 if(tag==='QC-052'&&getEvent('hold'))left+='<button id="compareFix" class="red under6">查看同单补写后的复审 →</button>';
 if(getEvent('incomplete'))left+=box('首次方案未通过行号校验。仅允许一次重新编写，必须覆盖行 '+getEvent('incomplete').expected.join('、')+'。');
 const suggest=getEvent('suggest');
 if(suggest)left+=box('增强图仅供比对，未写回原表。'+suggest.candidates.map((r,i)=>r?'第 '+(i+1)+' 行候选实测 '+(r[3]/1000).toFixed(3)+' 毫米。':'').join(''));
 if(mode.includes('回放'))left+='<button id="nextsample" class="under6">换一张主站样例</button>';
 html('sheet6',left);
 if($('compareFix'))$('compareFix').onclick=()=>fromSample(5);
 if($('nextsample'))$('nextsample').onclick=()=>fromSample(current+1);
 let right='<div class="rail6">'+names.map((v,j)=>'<button data-k="'+j+'" class="'+(i===j?'current':'')+'" '+((j===4?!has:!getEvent(fields[j]))?'disabled':'')+'>'+v+'</button>').join('')+'</div>';
 if(i===4&&has)right+=proofPanel(items);
 else if(!x)right+=box(working?'模型正在处理，已返回的步骤可随时查看。':getEvent('hold')?.error||'等待分析');
 else if(i===0){
  right+='<div class="row6"><h2>检验员还缺什么证据？</h2></div>'+unit('待补',x.missing)+unit('核对',x.check);
  const refs=Object.entries(x.refs||{});if(refs.length)right+='<h3>相似场景的取证建议</h3>'+refs.map(([a,b])=>unit(a,b)).join('');
  right+='<div class="sub6">以上资料用于选择核查方法，不能证明当前根因。</div>';
 }else if(i===1){
  right+='<div class="row6"><h2>逐行假设与反证</h2><span class="flag6">'+(mixed?'偏差方向相反':'仍需验证')+'</span></div>';
  for(let [n,h,t] of x.tests)right+='<div class="unit"><b>第 '+e(n)+' 行</b><div>'+e(h)+'<p class="subblock">'+e(t)+'</p></div></div>';
  right+=box(x.common)+'<p class="sub6">反证　'+e(x.counter)+'</p>';
 }else if(i===2)right+='<h2>8D 纠正措施报告 · 草稿</h2>'+x.draft.map((s,n)=>unit('D'+(n+1),s.replace(/^D\d[、. ]?/,''))).join('');
 else if(i===3){
  right+='<h2>'+(has?'待质量人员复核':'暂停交接')+'</h2>'+box(x.reason)+unit('冲突',[...x.block,...x.flags].join('、')||'未标记')+
    unit('覆盖',has?(rows.length?items.length+' 个异常或边界点均有取证计划':'无实测值，须补现场记录'):'未满足交接条件')+unit('权限','模型不能确认根因或批准放行。');
  if(tr.length)right+='<p class="cost6">'+tr.map(t=>e(t.model)+' ・ '+e(t.tail)).join('<br>')+'</p>';
 }
 if(i<4&&((i<3&&getEvent(fields[i+1]))||(i===3&&has)))right+='<button class="red under6" data-k="'+(i+1)+'">下一步 · '+names[i+1]+' →</button>';
 html('work6',right);$('work6').querySelectorAll('[data-k]').forEach(a=>a.onclick=()=>draw(+a.dataset.k));
 if(i===4&&has)bindProof(items);
 logView()
}
function proofPanel(items){
 let last=history.at(-1),pending=last?.type==='提交';
 let s='<h2>逐项复测 · 角色演练</h2><p class="sub6">演练记录仅保留在当前页面，可导出留存。归档无放行效力。</p>';
 if(!pending&&!archived){
 s+='<form id="proof6">';
 for(let r of items)s+='<div class="unit"><b>第 '+r.id+' 行</b><div class="fields"><label>量具号<input required maxlength="30" id="g'+r.id+'"></label><label>复测 mm<input required inputmode="decimal" id="v'+r.id+'"></label><label>不确定度 μm<input type="number" min="1" max="1000" required id="u'+r.id+'"></label></div></div>';
 s+='<label>复测方法与原始记录号<textarea id="remark6" required minlength="5" maxlength="300"></textarea></label><button class="red">工程师提交复核</button></form>';
 }else if(pending){
 s+=box(last.pass?'全部复测区间均严格位于公差内，待主管核对。':items.length?'仍存在超差或边界风险，须退回。':'仅有现场描述，暂不可按尺寸归档。')+'<label>审核意见<input id="why6" maxlength="160"></label><button id="back6">主管退回</button> <button class="red" id="close6" '+(last.pass?'':'disabled')+'>模拟归档</button>';
 }else s+=box('模拟归档完成，全部复测历史已保留。');
 return s+history.slice().reverse().map(h=>unit(h.type,h.note+' '+(h.checks||[]).map(t=>'第'+t.id+'行 '+t.gauge+' '+t.value+' mm ± '+t.uncertainty+' μm').join('，'))).join('')
}
function bindProof(items){
 function add(v){history.push({...v,time:new Date().toISOString()});status('');draw(4)}
 if($('proof6'))$('proof6').onsubmit=a=>{a.preventDefault();try{
 let t={note:$('remark6').value.trim()};if(t.note.length<5)throw Error('请补充复测方法和记录号');
 for(let r of items)t[r.id]={gauge:$('g'+r.id).value,value:$('v'+r.id).value,uncertainty:$('u'+r.id).value};
 add({type:'提交',...P.evidence(job.rows,t)})
 }catch(ex){status(ex.message)}};
 for(let [id,close] of [['back6',false],['close6',true]])if($(id))$(id).onclick=()=>{
 const note=$('why6').value.trim();if(note.length<4)return status('请补充至少四字审核意见');
 if(close&&!history.at(-1)?.pass)return status('证据不全');
 archived=close;add({type:close?'归档':'退回',note})};
}
$('case6').onchange=()=>fromSample(+$('case6').value);$('reset6').onclick=()=>fromSample(+$('case6').value);
$('json6').onclick=()=>download($('events6').textContent,'QC-整单证据.json','application/json');
$('doc6').onclick=()=>{
 if(working||getEvent('hold')||!result()||!P.audit(job.rows,result()))return;
 word(['工单智检　整单 8D 草稿 · 无放行效力',mode,job.station,job.note,...job.rows.map((a,i)=>'第'+(i+1)+'行 下限 / 上限 / 实测（mm） '+a.join(' / ')+' '+labels[checks[i].code]+' 差值 '+checks[i].delta+' μm'),...result().draft.map((s,i)=>'D'+(i+1)+' '+s),...result().tests.map(t=>'第'+t[0]+'行 '+t.slice(1).join('　')),result().common,result().counter,getEvent('review').reason,...history.map(t=>JSON.stringify(t)),...traces().map(t=>t.model+' '+t.tail+' '+t.tokens+' tokens')])
};
if(local){$('remote6').hidden=false;$('mode6').add(new Option('四行检测表图片','sheet'));put('context6','本机服务 · 可授权实时调用')}
$('edit6').onclick=()=>{
 if(working)return;
 $('station6').value=job.station||'精车';$('note6').value=job.note||'';$('csv6').value=(job.rows||[]).map(r=>r?.join('  ')||'').join('\n');
 status('');$('form6').hidden=false;$('key6').value='';$('call6').checked=false;$('call6').onchange();$('plus6').checked=false;$('secrets6').hidden=true;$('mode6').value=job.rows?.length?'order':'text';$('mode6').onchange()
};
$('cancel6').onclick=()=>{status(getEvent('hold')?.error||'');$('key6').value='';$('form6').hidden=true};
$('call6').onchange=()=>{$('secrets6').hidden=!$('call6').checked;
 put('hint6',$('call6').checked?'点击开始后，本次脱敏资料会发送至主站。取消勾选可改为本机复算。':'本地运行公差复算、资料检索和规则草稿，原始数据留在浏览器。')};
$('mode6').onchange=()=>{$('numbers6').hidden=$('mode6').value!=='order';$('image6').hidden=$('mode6').value!=='sheet'};
async function imageData(){
 const f=$('file6').files[0]||(await (await fetch('input5.jpg')).blob());
 if(!['image/jpeg','image/png'].includes(f.type)||f.size>350000)throw Error('请上传 350 KB 内 JPEG 或 PNG 表格');
 return new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(f)})
}
async function send(o,key){
 let res=await fetch('/studio-api/whole',{method:'POST',headers:{'Content-Type':'application/json','X-Role-Key':key},body:JSON.stringify(o),signal:AbortSignal.timeout(230000)});
 if(!res.ok)throw Error((await res.json()).error||'本机服务未授权');
 const reader=res.body.pipeThrough(new TextDecoderStream()).getReader();let buf='';
 while(true){
  const r=await reader.read();if(r.done)break;buf+=r.value;const lines=buf.split('\n');buf=lines.pop();
  for(let s of lines.filter(Boolean)){
   let a=JSON.parse(s);events.push(a);if(a.step==='compute'){job.rows=a.rows;checks=a.decision}
   const ix=['inspect','engineer','writer','review'].indexOf(a.step);
   draw(ix<0?selected:ix);status(a.step==='incomplete'?'取证行号不齐，正在尝试一次补写':a.error||({read:'双读结束，核对图像可读性',start:'正在读取工单',compute:'复算完成',inspect:'已核查缺失证据',engineer:'已列出逐行取证计划',writer:'正在独立核对草稿',review:'复核完成',ready:'可交接给工程师复测'}[a.step]||'正在处理'))
  }
 }
 if(buf.trim()||!['hold','ready'].includes(events.at(-1)?.step))throw Error('主站连接中断，禁止交接')
}
$('form6').onsubmit=async ev=>{
 ev.preventDefault();if(working)return;
 try{
 const m=$('mode6').value,remote=local&&$('call6').checked;
 const o={station:$('station6').value.trim(),note:$('note6').value.trim(),mode:m==='sheet'?m:'order',rows:m==='order'?P.parse($('csv6').value):[]};
 if(/(?:gk-|sk-|Bearer )[a-zA-Z0-9_-]{10,}/i.test(o.station+' '+o.note))throw Error('请移除疑似密钥后再提交');
 if(!o.station||!o.note)throw Error('工位和现场描述均需填写');
 if(m==='sheet'&&!remote)throw Error('图片双读需本机授权，或使用首页本地 OCR');
 if(remote&&!$('key6').value)throw Error('请提供本机检验员临时口令');
 if(m==='sheet')Object.assign(o,{serial:$('serial6').value,order:$('seq6').value,gain:true,image:await imageData()});
 working=true;$('form6').hidden=true;status('');job={rows:o.rows,note:o.note,station:o.station,serial:o.serial,order:o.order};
 mode=remote?'主站实时分析':'本地复算 · 规则草稿';events=[];start=performance.now();reset();draw(0);
 if(remote)await send({...o,advanced:$('plus6').checked,consent:true},$('key6').value);
 else{events=makeLocal(o);status(getEvent('hold')?.error||'已完成本地复算与检索。未请求云端模型。')}
 }catch(ex){if(working)events.push({step:'hold',error:'本次未完成，请人工复核'});err(ex)}finally{$('key6').value='';$('call6').checked=false;if(working){working=false;draw(selected)}}
};
let net=null,photoVersion=0,observations=null;
const categories=['夹杂','凹痕','油斑','浅坑','冲孔','线性划痕','花斑'];
html('photos6',categories.map((x,i)=>'<option value="'+i+'">留出样张 0'+(i+1)+'</option>').join(''));
$('photos6').onchange=()=>{$('upload6').value='';loadPhoto()};$('upload6').onchange=loadPhoto;$('again6').onclick=loadPhoto;
async function loadPhoto(){
 const token=++photoVersion,n=+$('photos6').value,file=$('upload6').files[0];let src;
 try{
 put('prediction6','正在读取本地分类器…');
 if(file&&(file.size>2000000||!['image/jpeg','image/png'].includes(file.type)))throw Error('请选择 2 MB 以内的 JPEG 或 PNG。');
 src=file?URL.createObjectURL(file):'steel6-'+n+'.jpg';const p=$('pic6');p.src=src;
 if(!file&&!observations)observations=await get('observations6.json').catch(()=>null);
 net=net||await get('steel6.json');await p.decode();if(token!==photoVersion)return;
 if(p.naturalWidth!==400||p.naturalHeight!==400)throw Error('请输入 400 × 400 图块。其他机位需先验证适用性。');
 let c=document.createElement('canvas');c.height=c.width=400;let g=c.getContext('2d');g.drawImage(p,0,0);
 const start=performance.now(),val=classifySteel(steelFeatures(g.getImageData(0,0,400,400).data),net),ms=performance.now()-start;
 let idx=val.scores.map((p,i)=>i).sort((a,b)=>val.scores[b]-val.scores[a]),winner=idx[0],suggestion=P.find('钢板 '+categories[winner],shelf)[0];
 const uncertain=val.scores[winner]-val.scores[idx[1]]<.05;
 const ref=file?null:observations?.[n],disagree=!!ref&&ref.out.choice!==winner;
 const lead=uncertain?'前两类接近，需核对原图':'优先排查 · '+categories[winner];
 html('prediction6','<div class="row6"><h2>'+lead+'</h2><span class="tag6">本机 '+ms.toFixed(1)+' ms</span></div>'+
 idx.map(k=>'<div class="class6 '+(k===winner?'winner6':'')+'"><span>'+categories[k]+'</span><div><i style="width:'+val.scores[k]*100+'%"></i></div><b>'+(val.scores[k]*100).toFixed(1)+'%</b></div>').join('')+
 box((file?'上传图片，无参考标签。':'原始标注为'+categories[n]+'。')+(uncertain?'前两项差距不足 5 个百分点，保留两种可能。':suggestion?.check||'核对原图与同批零件。'))+
 '<p class="sub6">模型仅在七类已知缺陷间排序，没有正常类。分数不能解释为合格概率。图片不上传，耗时不含下载与解码。</p><button id="sendSteel" class="red">建立待核工单 →</button>'+
 (ref?'<details><summary>对照千问 Max 的历史意见 · '+(disagree?'首选不同':'首选相同')+'</summary>'+unit('回放',categories[ref.out.choice]+'。'+ref.out.why)+unit('建议',ref.out.check)+'<p class="sub6">主站回执 '+e(ref.trace.tail)+'。使用七张已标注的参考图，不会上传新图片。210 张中两者有 164 次首选相同，其中 8 次共同答错。</p></details>':'')+
 '<p class="sub6">图源与训练数据为 Jiang、Wang 的 <a href="https://doi.org/10.5281/zenodo.14264153">CR7-DET</a> · CC BY 4.0</p>');
 $('sendSteel').onclick=()=>{if(working){menu(0);return}menu(0);$('edit6').click();$('mode6').value='text';$('mode6').onchange();$('station6').value='冷轧钢板';$('note6').value='钢板图像疑似'+categories[winner]+(uncertain?'或'+categories[idx[1]]+'，两项接近，需补拍':'')+'，本地分类器提示，尚无人工确认。'+(file?'用户图块。':'样张 '+(n+1)+'。')+(disagree?'主站意见不同，建议独立复查。':'')};
 }catch(x){if(token===photoVersion)put('prediction6',x.message||'无法解析图片')}
 finally{if(file&&src)URL.revokeObjectURL(src)}
}
let stats;
async function study(){
 try{stats=stats||await get('evidence6.json');display(0)}catch{put('stats6','请重新加载验证记录或查阅仓库。')}
}
function display(n){
 const data=stats.panels[n];
 html('groups6',stats.panels.map((x,i)=>'<button data-group="'+i+'" class="'+(n===i?'on':'')+'">'+e(x.label)+'</button>').join(''));
 $('groups6').querySelectorAll('button').forEach(t=>t.onclick=()=>display(+t.dataset.group));
 html('stats6','<div class="layout"><article><h2>'+e(data.title)+'</h2>'+kpis(data.kpi)+'<div class="scroll6"><table>'+data.table.map((r,i)=>'<tr>'+r.map(v=>i?'<td>'+e(v)+'</td>':'<th>'+e(v)+'</th>').join('')+'</tr>').join('')+'</table></div></article><article><h2>如何解释结果</h2>'+data.notes.map((v,i)=>unit('0'+(i+1),v)).join('')+'<a class="cta6" download href="'+e(data.link)+'">下载逐条记录 ↓</a></article></div>');
}
$('down6').onclick=()=>download(JSON.stringify(stats,null,2),'工单智检-6.0.json','application/json');
Promise.all([get('sample6.json'),get('shelf6.json')]).then(([s,d])=>{samples=s;shelf=d;if(!mode&&!working)fromSample(0)}).catch(()=>status('样例加载失败，请检查当前连接。'));
})();
