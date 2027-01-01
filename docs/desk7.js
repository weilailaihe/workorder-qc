'use strict';
const $=s=>document.getElementById(s), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const btn=(id,label,hot=false)=>`<button type="button" id="${id}" class="${hot?'hot':''}">${label}</button>`;
const field=(id,label,v='',type='text')=>`<label>${label}<input id="${id}" type="${type}" value="${esc(v)}" required></label>`;
const table=(heads,rows)=>`<div class="scroll"><table><thead><tr>${heads.map(x=>'<th>'+esc(x)+'</th>').join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
const tr=(a,b=false)=>'<tr'+(b?' class="bad"':'')+'>'+a.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>';
const click=(id,fn)=>$(id).onclick=async()=>{try{await fn()}catch(e){warn(e.message)}};
const roleNames=['检验员','工艺工程师','质量主管'], users=['inspect','process','review'];
const local=location.port==='5197'&&['localhost','127.0.0.1'].includes(location.hostname);
const date=(d=0)=>new Date(Date.now()+d*86400000).toLocaleDateString('sv-SE');
let contestMode=false,sid='',role=-1,online=false,orders=[],active='',page,loaded,lib,control,notice;
const view=$('view'),modal=$('modal'),dbKey='qc7-simulation';
function warn(m){if(modal.open){$('warning').textContent=m;return}clearTimeout(notice);$('toast').textContent=m;$('toast').hidden=false;notice=setTimeout(()=>$('toast').hidden=true,4200)}
function show(s){$('warning').textContent='';$('dialogBody').innerHTML=s;if(!modal.open)modal.showModal()}
$('close').onclick=()=>modal.close();
const load=async f=>{const r=await fetch(f);if(!r.ok)throw Error('无法读取 '+f+'，请通过 HTTP 或离线启动器打开');return r.json()};
async function api(path,d){
 const r=await fetch('/v7/'+path,{method:d?'POST':'GET',headers:{'Content-Type':'application/json','X-Session':sid},body:d?JSON.stringify(d):undefined});
 if(!r.ok)throw Error((await r.json()).error||'请求未完成');
 return path==='live'?r:path==='ledger.xlsx'?r.blob():r.json()
}
function download(data,name){let a=document.createElement('a');a.href=URL.createObjectURL(data instanceof Blob?data:new Blob([data],{type:'application/json'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2500)}
function login(){
 if(!local){show('<h2>公开演练 · 无需账号</h2><p>本页面在当前浏览器保存模拟工单。请勿录入业务原件或密钥。真实分权和模型调用需在本机服务运行。</p><p><a href="https://github.com/weilailaihe/workorder-qc#readme">下载本机版与启动说明 ↗</a></p>'+btn('clear','恢复模拟样例'));click('clear',()=>{if(confirm('仅重置本浏览器的 v7 演练工单？')){localStorage.removeItem(dbKey);active='';modal.close();render()}});return}
 show('<h2>本机工作区</h2><p>使用启动终端提供的角色口令。退出后仍保留已保存的数据库记录。</p><label>角色账号<select id="who">'+roleNames.map((t,i)=>`<option value="${i}">${t} · ${users[i]}</option>`).join('')+'</select></label>'+field('pass','角色口令（请勿输入平台密钥）','','password')+'<div class="actions">'+btn('enter','登录',true)+(sid?btn('exit','退出账号'):'')+'</div>');
 click('enter',async()=>{const d=await api('login',{user:users[+$('who').value],password:$('pass').value});if(sid)await api('logout',{});sid=d.sid;role=d.role;online=d.online;contestMode=d.contest===true;modal.close();await render()});
 if(sid)click('exit',async()=>{await api('logout',{});sid='';role=-1;online=false;contestMode=false;orders=[];modal.close();render()})
}
$('login').onclick=login;
const unit=(s,u)=>{let a=Number(s)*({mm:1000,'μm':1,um:1,cm:10000}[u]);if(!/^\d{1,9}(\.\d{1,6})?$/.test(s)||!(a>0&&a<1e7&&Math.abs(a-Math.round(a))<1e-7))throw Error('请输入正值，精度至整微米。');return Math.round(a)};
function normalize(rows){
 const v=rows.map(row=>{if(row.length!==4)throw Error('每行填写下限、上限、实测和单位');let z=row.slice(0,3).map(x=>unit(x,row[3]));if(z[0]>=z[1])throw Error('下限必须小于上限');return z.map(x=>(x/1000).toFixed(3))});
 if(!v.length||v.length>12||new Set(v.map(String)).size!==v.length)throw Error('支持 1 至 12 行，重复行请核对');return v
}
const verdict=rows=>rows.map(([a,b,x],i)=>{let [l,h,v]=[a,b,x].map(t=>unit(t,'mm'));return {id:i+1,code:v<l?'L':v>h?'H':[l,h].includes(v)?'B':'N',delta:Math.max(l-v,v-h,0)}});
const labels={H:'高于上限',L:'低于下限',N:'区间内',B:'恰在边界'};
function seeds(){
 return [['YC-007','阀体铰孔','更换工装后两处偏差方向相反',[['97.525','97.575','97.586'],['83.500','83.540','83.491'],['63.850','63.902','63.902']]],['YC-009','轴套精车','外径比下限低 1 微米',[['20.005','20.025','20.004']]],['YC-011','电池托盘','换班后抽检槽深异常',[['12.020','12.060','12.065']]]].map(([id,station,issue,rows],i)=>({id,station,issue,rows,decision:verdict(rows),rev:1,state:'待签收',due:date(1-i),created:new Date(Date.now()-(i+1)*86400000).toISOString(),updated:new Date(Date.now()-(i+1)*86400000).toISOString(),rounds:[],checks:[],trail:[{role:'检验员',action:'创建',rev:1,comment:'交工艺工程师核实',at:new Date(Date.now()-(i+1)*86400000).toISOString()}]}))
}
function simulate(p){
 let o=structuredClone(orders.find(t=>t.id===p.id)),at=new Date().toISOString();
 if(p.action==='创建'){
  const rows=normalize(p.rows),decision=verdict(rows);if(decision.every(x=>x.code==='N'))throw Error('无异常，无需建单');
  o={id:'DEMO-'+Date.now().toString().slice(-7),state:'待签收',rows,decision,rev:0,issue:p.issue,station:p.station,source:{claim:p.claim,gauge:p.gauge,photoRef:p.photoRef,serviceId:p.serviceId,maintenance:p.maintenance,prior:p.prior,reference:p.reference&&normalize(p.reference)},due:p.due,created:at,rounds:[],checks:[],trail:[]};
 }else if(o.rev!==p.rev)throw Error('请刷新工单');
 const states={'签收':['待签收','整改中'],'送审':['整改中','待复核'],'退回':['待复核','整改中'],'归档':['待复核','已归档']};
 if(p.action!=='创建'&&states[p.action][0]!==o.state)throw Error('当前阶段不允许该操作');
 if(p.action==='送审'){
  if(o.rounds.some(x=>x.record===p.record))throw Error('记录号请勿重复');
  o.checks=p.checks.map((r,i)=>{let v=unit(r.value,'mm'),u=unit(r.u,'um');return {...r,row:i+1,ok:v-u>unit(o.rows[i][0],'mm')&&v+u<unit(o.rows[i][1],'mm')}});
  o.rounds.push({...p,at,checks:o.checks});
 }
 if(p.action==='归档'&&(!o.checks.length||o.checks.some(c=>!c.ok)))throw Error('复测仍有风险，只能退回');
 if(p.action!=='创建')o.state=states[p.action][1];o.rev++;o.updated=at;
 o.trail.push({at,rev:o.rev,action:p.action,role:roleNames[{'创建':0,'签收':1,'送审':1,'退回':2,'归档':2}[p.action]],comment:p.comment||'交工艺工程师核实'});
 localStorage.setItem(dbKey,JSON.stringify([o,...orders.filter(x=>x.id!==o.id)]));return o
}
async function save(p){let o=sid?await api('change',p):simulate(p);active=o.id;modal.close();if(location.hash!=='#case')location.hash='case';else await render();warn('已记录 · '+o.state)}
function requireFields(ids){return Object.fromEntries(ids.map(k=>{let value=$(k).value.trim();if(!value)throw Error('请补充所有字段');return [k,value]}))}
function trial(){
 show(`<h2>模型说在公差内，你怎么看？</h2><p>模拟轴套外径，下限 20.005 mm，上限 20.025 mm。<a href="index.html">查看两份原始意见 ↗</a></p>${field('x','实测值 · mm','20.004')}<div class="actions">${btn('recalc','独立复算',true)}${btn('edge','试试边界')}</div><div id="result"></div>`);
 click('recalc',()=>{let row=normalize([['20.005','20.025',$('x').value.trim(),'mm']])[0],v=verdict([row])[0];$('result').innerHTML=`<div class="notice">${labels[v.code]} · ${v.code==='B'?'恰在限值':v.code==='N'?'未超限':'超出 '+v.delta+' μm'}<br>${v.code==='N'?'本测点位于区间内，其他测点仍需核对。':'请核查量具校准和测量不确定度，不能据此自动放行。'}</div>`+(v.code==='N'?'':btn('createFrom','填入新工单'));if($('createFrom'))click('createFrom',()=>create([row],'轴套精车','外径待复核'))});click('edge',()=>{$('x').value='20.005';$('recalc').click()})
}
function eventsUI(events){
 const steps=['retrieve','compute','inspect','engineer','writer','review'],titles=['案例检索','独立复算','补证检查','工艺追因','8D 起草','独立审核'];
 return '<div class="steps">'+steps.map((s,i)=>`<span class="${events.some(e=>e.step===s)?'done':''}">${titles[i]}</span>`).join('')+'</div>'+events.map(e=>{let traces=(e.repairs?.length?'首答字段异常，已补查 · ':'')+[...(e.traces||[]),...(e.repairs||[]).map(r=>r.trace)].map(t=>`${t.reused?'复用原回执 · ':''}${esc(t.model)} · ${t.tokens} tokens · ${t.ms} ms · 约 ¥${Number(t.yuan||0).toFixed(5)} · 尾号 ${esc(t.tail)}`).join(' / ');let msg=(e.evidenceReview?.manual?.length?'等待人工解释 '+e.evidenceReview.manual.map(i=>'D'+i).join('、'):'')||(e.routing?e.routing.models+' · '+e.routing.reasons.join(' / ')+' · 读表约 ¥'+Number(e.routing.fee).toFixed(5):'')||e.conflicts?.join('；')||e.error||e.missing||e.common||e.reason||e.draft?.[1]||e.cards?.[0]?.source||e.result?.draft?.[7]||'查看证据';return `<details><summary>${titles71[e.step]||titles[steps.indexOf(e.step)]||({ready:'待人工复核',read:'读表',stop:'暂停'}[e.step]||'记录')}　${esc(msg)}</summary>${brief71(e)}<small>${traces}</small><details><summary>阶段原始字段</summary><pre>${esc(JSON.stringify(e,null,2))}</pre></details></details>`}).join('')
}
function create(rows=[['97.525','97.575','97.586'],['83.500','83.540','83.491']],station='阀体铰孔',issue='更换工装后，首检尺寸方向相反'){
 if(local&&!sid)return login();
 if(sid&&role!==0)throw Error('请使用检验员账号创建');
 let draftId='',resume=false,requestId=crypto.randomUUID();
 show(`<h2>新建异常工单</h2><small>${sid?'检验员提交后指派给工艺工程师':'公开演练只保存在此浏览器，请勿录入真实数据'}</small>${sid?'':'<p><a id="sheet71" href="#trace">导入检测表示例</a>　<a id="steel71" href="#eye">上传钢板图</a></p>'}${field('station','工位',station)}${field('issue','异常描述 · 最多 80 字',issue)}<label>下限、上限、实测、单位（mm / μm / cm）<textarea id="rows" rows="3">${esc(rows.map(r=>r.join(', ')+', mm').join('\n'))}</textarea></label>${field('due','整改截止日期',date(2),'date')}${tools8()}<div class="actions">${btn('check','本地复算')}${btn('send','提交并分派',true)}</div>${online?'<details><summary>使用主站或已配置的社区模型</summary>可选 <a href="input5.jpg" target="_blank">S1206 格式图</a>（≤350 KB，读表会替换测点）<label>表号<input id="serial8" value="S1206" pattern="S[0-9]{4}"></label><label>列序（N 公称、L 下限、H 上限、X 实测）<select id="order8"><option>HXLN</option><option>NLHX</option><option>XNLH</option><option>LHNX</option><option>NXHL</option><option>HXNL</option><option>LNXH</option><option>XLHN</option></select></label><input type="file" id="raw" accept="image/png,image/jpeg"><label><input id="allow" type="checkbox"> 本次同意发送脱敏数据并使用服务端额度</label>'+btn('run','实时协作')+'</details>':''}<div id="preview"></div>`);
 for(const key of ['sheet71','steel71'])if($(key))$(key).onclick=()=>modal.close();
 bindPhoto8();
 const input91=sid?mount91():()=>({});
 if(sid){
   $('rows').parentElement.insertAdjacentHTML('beforebegin','<details><summary>本机识别新表 · 无云端调用</summary>四行等宽框表，表头 MIN、MAX、ACT，单位 mm。请先清空或保存未提交内容。<a href="probe9-0.jpg" target="_blank" download>下载脱敏样表</a><input type="file" id="ocr9" accept="image/png,image/jpeg"><div id="match9"></div></details>');
   $('ocr9').onchange=async function(){
     const file=this.files[0], box=$('match9');
     if(!file)return;
     this.disabled=true;$('rows').value='';draftId='';resume=false;requestId=crypto.randomUUID();if($('raw'))$('raw').value='';
     box.textContent='正在本机核对原表…';
     try{
       if(file.size>350000)throw Error('图片须小于350 KB');
       const src=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(file)});
       const result=await api('photo9',{image:src.split(',')[1]});
       box.textContent=result.reason;
       if(result.pending)return;
       const rows=result.rows.map(r=>r.join(', ')+', mm').join('\n');
       const pre=document.createElement('pre');pre.textContent=rows;
       const button=document.createElement('button');button.textContent='已逐行核对，替换测点';
       button.onclick=()=>{$('rows').value=rows;draftId='';resume=false;requestId=crypto.randomUUID();box.textContent='已导入，请本地复算';if($('raw'))$('raw').value=''};
       box.append(pre,button);
     }catch(e){box.textContent=e.message}finally{this.disabled=false}
   }
 }
 const data=()=>{let d=requireFields(['station','issue','rows','due']);if(d.issue.length>80||d.station.length>32)throw Error('工位最多32字，描述最多80字');return {...d,rows:d.rows.split(/\n/).map(s=>{let r=s.trim().split(/[,，\s]+/);return r.length===3?r.concat('mm'):r})}};
 click('check',()=>{let a=normalize(data().rows);$('preview').innerHTML=rowTable({rows:a,decision:verdict(a)})+compare8(a,source8()).map(t=>'<p class="notice">'+esc(t)+'</p>').join('')});
 click('send',()=>{let d=data(),source=source8(),issues=compare8(normalize(d.rows),source);if(issues.length)throw Error(issues.join('；'));return save({...d,...source,...input91(false),draftId,requestId,action:'创建'})});
 if(online)click('run',async()=>{
  if(!$('allow').checked)throw Error('请授权本次调用');
  const d=data(),f=$('raw').files[0],o={mode:'order',station:d.station,note:d.issue,consent:true,resume,...source8(),...input91(true)};
  if(f){if(f.size>350000)throw Error('图片过大');o.mode='sheet';o.serial=$('serial8').value.trim();o.order=$('order8').value;o.image=await new Promise((res,rej)=>{const r=new FileReader();r.onload=()=>res(r.result);r.onerror=rej;r.readAsDataURL(f)})}else o.rows=normalize(d.rows);
  $('close').disabled=true;modal.oncancel=e=>e.preventDefault();$('run').disabled=$('send').disabled=true;$('allow').checked=false;$('preview').innerHTML='正在处理，本次回执按阶段更新…';draftId='';
  try{const response=await api('live',o);let history=[],rest='';for await(const chunk of response.body.pipeThrough(new TextDecoderStream())){rest+=chunk;let lines=rest.split('\n');rest=lines.pop();for(let line of lines){if(!line)continue;let v=JSON.parse(line);let {ticket,...clean}=v;history.push(clean);if(v.step==='ready'){draftId=v.draftId;$('rows').value=history.find(t=>t.step==='compute').rows.map(r=>r.join(', ')+', mm').join('\n')}$('preview').innerHTML=eventsUI(history);if(ticket)checkpoint71(ticket,clean)}}resume=history.at(-1)?.canResume===true;$('run').textContent=resume?'核实后重试 · 可复用已有结果':'实时协作';if(!draftId)throw Error((history.at(-1)?.error||'协作暂停')+(resume?'。同一会话内 10 分钟内重试可复用相同输入的成功步骤。更改内容或到期将重新调用，请重新确认。':'。如需继续请人工核实后重新操作。'))}
  finally{$('close').disabled=false;modal.oncancel=null;if($('run'))$('run').disabled=$('send').disabled=false}
 })
}
function rowTable(o){return table(['测点','下限','上限','首检 mm','偏差 μm'],o.rows.map((r,i)=>{let t=o.decision[i];return tr([i+1,...r,labels[t.code]+(t.delta?' '+t.delta:'')],t.code!=='N')}))}
function act(o,action){
 const retest=action==='送审';
 show(`<h2>${o.id} · ${action}</h2>${rowTable(o)}${retest&&!sid?'<p>演练数据已自动填入。真实复测须由工程师逐项录入。</p>':''}${retest?o.rows.map((r,i)=>`<div class="two">${field('v'+i,'第 '+(i+1)+' 行复测 mm',sid?'':o.rounds.length?((+r[0]+ +r[1])/2).toFixed(3):r[2])}${field('u'+i,'不确定度 μm',sid?'':'2')}</div>`).join('')+field('gauge','量具编号',sid?'':'G022')+field('record','唯一记录号',sid?'':'R0'+(o.rounds.length+1))+field('method','复测方法',sid?'':'同件换量具交叉复测') :''}${field('comment','操作依据',sid?'':({'签收':'核对工装更换时间和量具状态','送审':'提交本轮复测数据，请主管复核','退回':'仍有读数触限，需补充复测','归档':'证据核对完成，仅归档记录'})[action])}<div class="actions">${btn('do','确认'+action,true)}</div>`);
 if(sid&&o.proof91&&(retest||action==='归档'))$('comment').parentElement.insertAdjacentHTML('beforebegin','<label><input type="checkbox" id="ind92">'+(retest?'已用不同量具独立复测，记录号未复用':'已查验首检和复测原件、量具及其来源')+'</label>');
 click('do',()=>{let p={action,id:o.id,rev:o.rev,...requireFields(retest?['gauge','record','method','comment']:['comment'])};if($('ind92'))p[retest?'independent':'confirmedOrigin']=$('ind92').checked;if(retest)p.checks=o.rows.map((r,i)=>({value:$('v'+i).value.trim(),u:$('u'+i).value.trim()}));return save(p)})
}

const historyHTML=o=>o.trail.slice().reverse().map(t=>`<div class="line"><strong>v${t.rev}　${esc(t.action)} · ${esc(t.role)}</strong><small>${esc(new Date(t.at).toLocaleString())}</small><br>${esc(t.comment)} ${sid?`<button class="compact" data-rev="${t.rev}">快照</button>`:''}</div>`).join('');
function report(o){
 window.scrollTo(0,0);
 let draft=o.ai?.events.find(e=>e.result)?.result.draft||['检验员提交，工艺工程师整改，质量主管复核。',o.issue,'建议核实同批次影响范围，待人工决定处置。','根因尚未确认，复核量具、工装与记录。',o.rounds.at(-1)?.comment||'等待整改方案。','复测见下方记录。','核对工艺变更记录，评估是否更新首检计划。','以末尾操作日志为准。'];
 view.innerHTML=`<div class="actions noPrint">${btn('back','← 工单')}${btn('print','打印 / 保存 PDF',true)}${btn('json','导出 8D JSON')}${sid&&role===2&&!o.rounds.length?btn('review72','对照首检核查 8D'):''}</div><article class="paper"><div class="tag">${sid?'本机记录':'模拟记录'}　/　${esc(o.id)}　/　v${o.rev}</div><h1>${esc(o.station)} · 8D 复核报告</h1><p>${esc(o.issue)} · ${esc(o.state)} · ${o.ai?'初稿来自模型，原文保留':'规则初稿'}，不作为放行依据</p>${rowTable(o)}${trace8(o)}${draft.map((x,i)=>`<div class="line"><strong>D${i+1}　${['分工','现象','遏制','原因','纠正','验证','预防','签批'][i]}</strong>${esc(x)}</div>`).join('')}<h2>复测证据</h2>${rounds(o)||'尚未复测'}<h2>历史记录</h2>${historyHTML(o)}</article>`;
 if($('review72'))click('review72',()=>checkReport72(o,draft));
 click('back',render);click('print',()=>window.print());click('json',()=>download(JSON.stringify({...o,draft},null,2),o.id+'-8D.json'));snapshots(o)
}
function snapshots(o){document.querySelectorAll('[data-rev]').forEach(b=>b.onclick=async()=>{try{show('<h2>只读版本快照</h2><pre>'+esc(JSON.stringify(await api('version?id='+encodeURIComponent(o.id)+'&rev='+b.dataset.rev),null,2))+'</pre>')}catch(e){warn(e.message)}})}
const rounds=o=>o.rounds.slice().reverse().map(r=>`<div class="line"><b>${esc(r.record)} · ${esc(r.gauge)}</b>　${esc(r.method)}${table(['测点','复测 mm','± μm','审核'],r.checks.map(c=>tr([c.row,c.value,c.u,c.ok?'区间在限内':'触限，退回'],!c.ok)))}</div>`).join('');
const overdue=o=>o.state!=='已归档'&&o.due<date();
function main(){
 const o=orders.find(t=>t.id===active)||orders[0];if(o)active=o.id;
 const risk=o?.checks.some(c=>!c.ok),action=o?({'待签收':'签收','整改中':'送审','待复核':'退回'})[o.state]:null,can=!sid||(action==='退回'?role===2:role===1);
 const focus=o?.decision.find(d=>d.code==='H'||d.code==='L')||o?.decision[0];
 view.innerHTML=`<article class="hero"><div class="row"><div><b>01　/　首件检验　　${sid?'本机协作':'交互演练'}</b><h1>两个模型读对了尺寸，<br>却都漏掉了 1 微米。</h1><p>首检读数 20.004 mm，下限 20.005 mm。改一个数字，亲自复算。</p><div class="actions">${btn('trial','15 秒 · 挑战 AI',true)}${btn('add','30 秒 · 现场验证')}${btn('walk','90 秒 · 走完流程')}</div></div><div><div class="big">−1 μm</div><p class="red">低于下限，暂停交接</p><a href="#trace">双模型读表及回执 ↗</a><br><a href="lab8.html">找出表单冲突 ↗</a><br><a href="check81.html">断股识别与错例 ↗</a></div></div></article>
 ${o?`<div class="grid"><article><div class="row"><strong class="tag">${esc(o.id)}　/　${esc(o.state)}</strong><select style="width:auto" id="choice" aria-label="切换工单">${orders.map(x=>`<option value="${esc(x.id)}" ${x.id===o.id?'selected':''}>${esc(x.id+' · '+x.station)}</option>`).join('')}</select></div>
 <h2>${esc(o.issue)}</h2><small>${esc(o.station)} · 指派工艺工程师 · 截止 ${esc(o.due)} ${overdue(o)?'<b class="red">已逾期</b>':''}</small>
 ${rowTable(o)}${o.proof91?`<details><summary>独立量具记录 · ${esc(o.proof91.drawing)} / ${esc(o.proof91.serial)}</summary><pre>${esc(JSON.stringify(o.proof91,null,2))}</pre></details>`:""}<p class="muted">正值尺寸按整数微米独立复算，恰在边界也须复测。</p>
 ${rounds(o)}
 <div class="${risk?'notice':'ok'}">${o.state==='已归档'?'复核完成，仅归档记录。':risk?'复测区间仍有触限项，禁止归档。':o.state==='待复核'?'复测区间均在限内，等待主管确认。':'测点 '+focus.id+' '+labels[focus.code]+'，请核实量具和现场记录。'}</div>
 <div class="actions">${action&&can?btn('action',action==='送审'?'填写复测并送审':action,true):''}${action==='退回'&&can?'<button id="archive" '+(risk?'disabled':'class="hot"')+'>归档</button>':''}${btn('rep','8D 报告')}${btn('match','查相似记录')}</div>
 ${o.ai?eventsUI(o.ai.events):''}</article><article><div class="row"><h2>流转记录</h2><b class="tag">版本 ${o.rev}</b></div><div class="steps">${['待签收','整改中','待复核','已归档'].map(x=>`<span class="${x===o.state?'active':''}">${x}</span>`).join('')}</div>${historyHTML(o)}
 <div class="line"><b>${sid?'账号权限独立校验':'演练提示'}</b><p>${sid?'切换账号后继续同一张工单。':'签收后按首测值送审，观察拦截。退回后用新记录号再测，核对两轮记录。'}</p></div></article></div>`:`<article><h2>${sid?'还没有工单':'登录本机账号'}</h2><p>${sid?'检验员点击“录入新单”即可建单。':'右上角登录后开始，口令由本机终端提供。'}</p></article>`}
 <article><div class="row"><h2>六角色协作 · 脱敏主站回放</h2><a href="proof72.html#paired">60 张同题对照 ↗</a></div><div id="play">加载记录…</div></article>`;
 click('trial',trial);click('add',()=>create());click('walk',()=>{if(!o)return create();$('rep').scrollIntoView({block:'center',behavior:'smooth'});warn(o.state==='已归档'?'请录入新单或切换未归档工单':'下一步 · '+action)});
 if(o){$('choice').onchange=e=>{active=e.target.value;main()};click('rep',()=>report(o));click('match',()=>cardsPage(o.station+' '+o.issue));if($('action'))click('action',()=>act(o,action));if($('archive'))click('archive',()=>act(o,'归档'));snapshots(o)}
 load('demo7.json').then(d=>{if($('play'))$('play').innerHTML=`<p>${esc(d.input.station)} · ${esc(d.input.note)}　${d.tokens} tokens · 约 ¥${d.cost.toFixed(5)} · ${d.seconds} 秒</p>`+rowTable({rows:d.input.rows,decision:verdict(d.input.rows)})+eventsUI(d.events)}).catch(()=>{if($('play'))$('play').innerHTML='<a href="order.html">打开离线工单记录</a>'})
}
function board(){
 const n=orders.length,closed=orders.filter(x=>x.state==='已归档'),onTime=closed.filter(x=>new Date(x.updated).toLocaleDateString('sv-SE')<=x.due).length;
 let avg=closed.reduce((a,x)=>a+(Date.parse(x.updated)-Date.parse(x.created))/60000,0)/(closed.length||1);
 const counts=f=>{const m=new Map;for(let o of orders){const k=f(o);m.set(k,(m.get(k)||0)+1)}return [...m].sort((a,b)=>b[1]-a[1])};
 const bars=(arr,cumulative=false)=>{let total=0;return arr.map(([k,v])=>{total+=v;return `<div class="row"><span>${esc(k)}</span><b>${v} 单 ${cumulative?' · 累计 '+Math.round(total*100/n)+'%':''}</b></div><div class="bar"><span style="width:${100*v/n}%"></span></div>`}).join('')||'暂无数据'};
 let cost=orders.flatMap(o=>o.ai?.events||[]).flatMap(e=>e.traces||[]).reduce((s,e)=>s+(e.yuan||0),0);
 const rate=(a,b)=>b?(100*a/b).toFixed(1)+'%':'—';
 view.innerHTML=`<div class="row"><h1>质量看板</h1>${btn('export',sid?'Excel 台账':'演练 JSON')}</div><div class="four">${[['当前工单',n],['已归档',closed.length],['待办逾期',orders.filter(overdue).length],['按时归档率',rate(onTime,closed.length)]].map(([k,x])=>`<article>${k}<div class="metric">${x}</div></article>`).join('')}</div>
 <div class="two"><article><h2>首要偏差帕累托图</h2>${bars(counts(o=>labels[o.decision.find(x=>x.code!=='N').code]),true)}<h2>工位分布</h2>${bars(counts(o=>o.station))}</article><article><h2>每日建单</h2>${bars(counts(o=>new Date(o.created).toLocaleDateString('sv-SE')).sort((a,b)=>a[0].localeCompare(b[0])))}<p>归档平均历时　<b>${closed.length?avg.toFixed(1)+' 分钟':'暂无'}</b></p><p>同工位同描述重复率　<b>${rate(n-counts(o=>o.station+':'+o.issue).length,n)}</b></p><p>已送人工复核占比　<b>${rate(orders.filter(o=>o.rounds.length).length,n)}</b></p><p>已关联回执估费　<b>¥${cost.toFixed(5)}</b></p><small>每单按首个非正常测点分类。费用不含未关联及失败调用。历时包括等待时间。</small></article></div>
 <article><div class="row"><h2>工位趋势 · 最近七天</h2><select id="site71" style="width:auto" aria-label="筛选工位"><option value="">全部工位</option>${Array.from(new Set(orders.map(o=>o.station))).map(x=>'<option>'+esc(x)+'</option>').join('')}</select></div><div id="days71"></div></article>
 <article><h2>回查工单</h2><div class="actions">${[...orders].sort((a,b)=>Number(overdue(b))-Number(overdue(a))||a.due.localeCompare(b.due)).map(o=>`<button data-record="${esc(o.id)}">${esc([o.id,o.station,overdue(o)?'逾期':o.state,o.due].join(' · '))}</button>`).join('')||'暂无工单'}</div></article>
 <article><h2>单工位回本测算</h2><small>可改假设，结果不代表工厂实际收益。部署费按 12 个月摊销，节省分钟需扣除补证、复核与返工。</small><div class="three">${[['vol','每月采用单数',210],['wage','人工时薪 / 元',60],['fee','月费 / 元',300],['deploy','部署费 / 元',3000],['time','假设每单净省 / 分钟',3],['api','模型费 / 单',0.015]].map(a=>field(...a,'number')).join('')}</div><div id="roi" class="ok"></div></article>`;
 function trend71(){
   let days=Array.from({length:7},(_,i)=>date(i-6)),site=$('site71').value;
   let g=days.map(d=>orders.filter(o=>(!site||o.station===site)&&new Date(o.created).toLocaleDateString('sv-SE')===d));
   $('days71').innerHTML=table(['工单',...days.map(d=>d.slice(5))],[tr(['当日新建',...g.map(b=>b.length)]),tr(['其中待办',...g.map(b=>b.filter(o=>o.state!=='已归档').length)]),tr(['其中逾期',...g.map(b=>b.filter(overdue).length)])])
 }
 $('site71').onchange=trend71;trend71();
 function estimate(){let [n,w,f,d,t,c]=['vol','wage','fee','deploy','time','api'].map(k=>+$(k).value),p=f+d/12+n*c;$('roi').textContent=n>0&&w>0&&Math.min(c,f,d)>=0?`每单需净省 ${(60*p/n/w).toFixed(2)} 分钟　·　预计每月净收益 ${(n*w*t/60-p).toFixed(2)} 元`:'请检查假设值'}
 view.querySelectorAll('input').forEach(e=>e.oninput=estimate);estimate();
 view.querySelectorAll('[data-record]').forEach(b=>b.onclick=()=>{active=b.dataset.record;location.hash='case'})
 view.insertAdjacentHTML('beforeend',board8(orders));click('export',async()=>download(sid?await api('ledger.xlsx'):JSON.stringify(orders),sid?'质量台账.xlsx':'模拟工单.json'))
}
async function cardsPage(query=''){
 lib=lib||await load('kb8.json');
 view.innerHTML=`<h1>从相似问题找反证</h1><p>${lib.length} 张模拟排查卡 · ${orders.length} 份当前工作区记录。归档记录优先，随后列出模拟排查卡。先核对来源再引用。</p><article>${field('query','查找工位、现象或事件',query||'轴套精车 外径 换班')}<div id="hits"></div></article>`;
 function find(){
 let q=$('query').value.trim();for(const [a,b] of Object.entries({"换了夹具": "更换工装", "换夹具": "更换工装", "交接班": "换班", "新批次": "换批", "再量一次": "重复测量", "临界值": "接近边界", "看不清": "照片模糊", "外圆直径": "外径", "内孔直径": "孔径", "线芯断裂": "断股", "划伤": "划痕"}))q=q.replaceAll(a,b);const terms=q.split(/\s+/).filter(Boolean);
 const rank=t=>terms.reduce((n,k)=>n+(t.includes(k)?5:0)+[...k].slice(1).filter((_,i)=>t.includes(k.slice(i,i+2))).length,0);
 let hits=lib.map(r=>[rank([r.station,r.item,r.event,r.source,r.hyp].join(' ')),r]).filter(a=>a[0]>0).sort((a,b)=>b[0]-a[0]).slice(0,9);
 $('hits').innerHTML=archive8(q,orders).map(o=>`<div class="line"><button data-go="${esc(o.id)}">${esc(o.id+' · '+o.station+' · '+o.issue+' · '+o.state)}</button></div>`).join('')+'<div class="three">'+hits.map(([,r])=>`<article><small>${r.id}　/　${r.kind}</small><h3>${r.station} · ${r.item}</h3><p>${r.event}后核实${r.hyp}的可能性。</p><p><b>待取证</b>　${r.source}</p><p><b>方法</b>　${r.test}</p><b class="red">${r.counter}</b></article>`).join('')+'</div>'+(hits.length?'':'未找到模拟卡，请核对原始记录。');
 view.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>{active=b.dataset.go;location.hash='case';main()})
 }
 $('query').oninput=find;find()
}

async function eye(){
 const names=['夹杂','凹痕','油斑','浅坑','冲孔','线性划痕','花斑'];
 view.innerHTML=`<h1>同一张钢板，两种纹理判断</h1><div class="grid"><article><div class="actions"><select id="example" aria-label="示例图">${names.map((t,i)=>`<option value="${i}">样张 ${i+1} · 标注${t}</option>`).join('')}</select><input id="upload" type="file" accept="image/jpeg,image/png" aria-label="上传冷轧表面图"></div><div class="row"><canvas width="400" height="400" id="photo"></canvas><div><p>局部放大 · 4 倍</p><canvas width="200" height="200" id="crop"></canvas></div></div><small>点击或移动光标复核局部。只接受 400 × 400 原始图块，在本浏览器处理。</small></article><article><h2>本地纹理分析</h2><div id="prediction">正在加载两套本地分类器…</div></article></div>`;
 const [m,a]=await Promise.all([load('texture7.json'),load('svm8.json')]);if(!$('photo'))return;
 const canvas=$('photo'),ctx=canvas.getContext('2d',{willReadFrequently:true});
 function crop(x,y){$('crop').getContext('2d').drawImage(canvas,Math.max(0,Math.min(350,x-25)),Math.max(0,Math.min(350,y-25)),50,50,0,0,200,200)}
 canvas.onpointermove=canvas.onclick=e=>crop(e.offsetX*400/canvas.clientWidth,e.offsetY*400/canvas.clientHeight);
 let seq=0;
 async function picture(src){
   const id=++seq,im=new Image();im.src=src;
   $('prediction').textContent='计算中…';ctx.clearRect(0,0,400,400);crop(200,200);
   try{await im.decode();if(id!==seq||!$('prediction'))return;
    if(im.width!==400||im.height!==400)throw Error('尺寸不匹配，请上传原始 400 × 400 图块');
    ctx.drawImage(im,0,0);crop(200,200);const p=ctx.getImageData(0,0,400,400).data,f=steelFeatures(p),features=f.concat(detail7(p)),old=vote8(features,a),z=decide7(features,m);
    const uncertain=z.unknown||z.conflict||old.uncertain||old.label!==z.label;
    $('prediction').innerHTML=`<div class="${uncertain?'notice':'ok'}">${z.unknown?'超出特征范围或分数低，拒绝定类':uncertain?'相似度低、两项接近或模型分歧，转人工复核':'候选 · '+names[z.label]+'，仍需人工确认'}</div><p>支持向量核分类器　${names[old.label]}　 /　树模型　${names[z.label]}</p>${z.scores.map((v,i)=>[v,i]).sort((a,b)=>b[0]-a[0]).map(([v,i])=>`<div class="row">${names[i]}<b>${(v*100).toFixed(1)}%</b></div><div class="bar"><span style="width:${v*100}%"></span></div>`).join('')}<small>上图为树模型得分，仅作排序。两模型使用同一划分。训练标签不含正常类，不能判定合格。</small><div class="actions">${btn('seek','打开复核建议')}<a href="order.html">图像转单 ↗</a></div>`;
    click('seek',()=>cardsPage('冷轧钢板 '+(z.unknown?'照片模糊':names[z.label])))
   }catch(e){if($('prediction'))$('prediction').textContent=e.message}
 }
 $('example').onchange=()=>picture('steel6-'+$('example').value+'.jpg');
 $('upload').onchange=async()=>{const f=$('upload').files[0];if(!f)return;if(f.size>2000000)return warn('图片超过 2 MB');const u=URL.createObjectURL(f);try{await picture(u)}finally{URL.revokeObjectURL(u)}};
 await picture('steel6-0.jpg')
}
function timed(){
 let records=JSON.parse(localStorage.getItem('timed7')||'[]');
 view.innerHTML=`<div class="row"><h1>人工复核计时实验</h1><a class="button hot" href="lab8.html">查看新一轮盲测与冲突记录 ↗</a></div><div class="two"><article><h2>找出全部待核行</h2><p>按参与编号交替安排人工和辅助条件。按下开始后计时，逐行确认超限与边界。页面隐藏将标记中断。仅测复核子任务，不代表整单工时。</p>${field('volunteer','匿名参与编号，勿填姓名','P01')}${btn('start','开始任务',true)}<div id="task"></div></article><article><h2>本浏览器的实际提交</h2><p>不同编号按相反顺序体验。每人完成 12 题。用时含核对及改选，错误与中断保留。</p><div id="stats"></div>${btn('times','下载原始记录')} ${btn('erase','清除记录')}</article></div>`;
 view.insertAdjacentHTML('beforeend','<article><h2>完整流程对照</h2><a href="timing8.html">记录六步模拟练习 ↗</a></article>');function stats(){let data=records.filter(r=>!r.interrupted);$('stats').innerHTML=table(['条件','次数','正确','平均秒数'],['人工','辅助'].map(g=>{const a=data.filter(r=>r.arm===g);return tr([g,a.length,a.filter(r=>r.ok).length,a.length?(a.reduce((v,r)=>v+r.seconds,0)/a.length).toFixed(2):'—'])}))+`<p>共 ${records.length} 次提交，含 ${records.length-data.length} 次中断。</p>`}stats();
 click('start',()=>{
  let id=$('volunteer').value.trim();if(!/^P[0-9]{2,4}$/.test(id))throw Error('请输入 P 加 2 至 4 位数字');
  let k=records.filter(r=>r.id===id&&!r.interrupted).length;if(k>=12)throw Error('该编号已完成 12 题');
  const aid=(Number(id.slice(1))+k)%2,arm=aid?'辅助':'人工';
  let rows=Array.from({length:6},(_,i)=>{const n=90543+k*299+i*357,l=n-9,h=n+24,x=[n,l-1,h+2,h,n,n+3][(i*5+k)%6];return [l,h,x].map(v=>(v/1000).toFixed(3))});
  let truth=verdict(rows).filter(v=>v.code!=='N').map(v=>v.id),changed=0,interrupted=false;
  $('start').disabled=true;$('volunteer').disabled=true;
  $('task').innerHTML=`<h3>第 ${k+1} 题 / 12　${arm}</h3>${rowTableBasic(rows)}${aid?'<p>程序提示，待核行 '+truth.join('、')+'。请核对原表。</p>':''}${btn('finish','提交结果',true)}`;
  const start=performance.now(),interrupt=()=>{interrupted=true};document.addEventListener('visibilitychange',interrupt);
  $('task').onchange=()=>changed++;
  click('finish',()=>{document.removeEventListener('visibilitychange',interrupt);let selected=[...$('task').querySelectorAll('input:checked')].map(t=>+t.value),ok=String(selected)===String(truth);
   records.push({id,k,arm,truth,selected,changed,seconds:+((performance.now()-start)/1000).toFixed(3),ok,interrupted,at:new Date().toISOString()});localStorage.setItem('timed7',JSON.stringify(records));$('task').textContent=interrupted?'已标记中断':ok?'结果一致':'正确行号为 '+truth;$('start').disabled=$('volunteer').disabled=false;stats()
  })
 });click('times',()=>download(JSON.stringify(records,null,2),'timing.json'));click('erase',()=>{if(confirm('删除本机计时记录？')){localStorage.removeItem('timed7');timed()}})
}
function rowTableBasic(rows){return table(['待核','下限','上限','实测'],rows.map((r,i)=>`<tr><td><label><input type="checkbox" value="${i+1}"> ${i+1}</label></td>${r.map(x=>'<td>'+x+'</td>').join('')}</tr>`))}
async function render(){
 page=location.hash.slice(1)||'case';
 try{
  orders=sid?await api('orders'):local?[]:JSON.parse(localStorage.getItem(dbKey)||'null')||seeds();
  $('login').textContent=sid?roleNames[role]+' · 切换账号':local?'登录本机':'公开演练 · 重置';
  $('mode').textContent=sid?'本机数据库 · '+roleNames[role]+(online?' · 可按次调用模型':' · 离线模式'):local?'本机服务 · 请登录':'公开演练 · 本机存储 · 无云端调用';
  $('date').textContent=date()+'　/　v9.0';
  document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('on',a.hash==='#'+page));
  if(local&&!sid&&['case','board'].includes(page)){view.innerHTML='<article><h1>质量复核工作台</h1><p>数据库仅向本机角色账号开放。公开演练数据不会写入本机工作库。</p>'+btn('in','登录',true)+'</article>';click('in',login);return}
  await ({case:main,trace:render71,board,cards:cardsPage,eye,bench:timed}[page]||main)()
 }catch(e){view.innerHTML='<article>'+esc(e.message)+'</article>'}
}
onhashchange=()=>{window.scrollTo(0,0);render()};render();
