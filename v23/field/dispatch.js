'use strict';
const el=id=>document.getElementById(id),e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const options=(list,value)=>list.map(a=>'<option '+(a===value?'selected':'')+'>'+e(a)+'</option>').join('');
const table=(headers,rows)=>'<div class="scroll"><table><thead><tr>'+headers.split(' ').map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(t=>'<td>'+e(t)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
function saveAs(name,text){let l=document.createElement('a');l.href=URL.createObjectURL(new Blob([text]));l.download=name;l.click();setTimeout(()=>URL.revokeObjectURL(l.href),3000)}
let state=Chain.demo(sample),active=0,role='全部岗位',progress='全部进度',place='所有去向',pageNo=0,staged=null,simulation=true;
let filtered,shown,choice=0,dirty=false,epoch=0,request=0,shownId=null;
const allow=()=>!dirty||window.confirm('当前进度尚未导出。确定放弃并切换？选取消可先保存含历史的交接包。');
function touch(){epoch++;dirty=true;el('sendCard').hidden=el('verifySaved').hidden=true}
function swap(next,sim){
 Chain.packet(next);
 if(!allow())return;
 epoch++;dirty=false;state=next;simulation=sim;active=pageNo=choice=0;place='所有去向';role='全部岗位';progress='全部进度';el('queryPart').value='';el('sendCard').hidden=el('verifySaved').hidden=true;el('owner').value=el('due').value='';draw();return true
}
window.addEventListener('beforeunload',ev=>{if(dirty){ev.preventDefault();ev.returnValue=''}});
function compareText(view){
 if(!view.rows.length)return '<p>本次没有可对比的既有补证任务。新增和移出工件请另行确认。</p>';
 return '<h3>整件重开 '+(view.redo+view.retained)+' 项，按岗位重开 '+view.redo+' 项</h3><p>变更件保留 '+view.retained+' 项已补证记录。能按岗位处理的脚本也可做到。仅计任务，不折算工时。</p>'+table('批次 件号 岗位 原责任人 原凭证 处理 变更依据',view.rows.slice(0,8))+'<small>移出待确认的主管待办另列。显示前 8 项。实际签认需回查原件。</small>'
}
async function download(){
 const token=epoch;el('json').disabled=true;
 try{
   const raw=await Handoff.wrap(state);
   if(epoch!==token)throw Error('记录已变化，请重新保存');
   saveAs('QC23-交接.json',raw);el('sendCard').hidden=el('verifySaved').hidden=false;el('sendNotes').textContent=Shift.statement(state,JSON.parse(raw).checksum);
   el('note').textContent='已发起下载，'+(new TextEncoder().encode(raw).length/1e6).toFixed(2)+' MB。可选回刚下载的文件核对，完成前仍保留退出提醒。'
 }catch(x){el('note').textContent=x.message}finally{el('json').disabled=false}
}
const run=fn=>{try{el('note').textContent='';fn()}catch(x){el('note').textContent=x.message}};
function diffText(rows){
 return table('批件 字段 原值 新值 复核岗位',rows.slice(0,30).flatMap(x=>x.changes.map(t=>[x.lot+' / '+x.part,t.name,JSON.stringify(t.old),JSON.stringify(t.value),x.jobs.map(k=>Chain.roles[k]).join('、')])))
}
function draw(){
 const a=state.a,t=Chain.tasks(state),done=t.filter(x=>x.status==='已补证').length,rev=state.series.length;
 el('source').textContent=(simulation?'模拟数据 · 含模拟补证':'本机导入 · 未经鉴真')+'　/　'+a.doc.id+'　/　第 '+(1+rev)+' 版';
 el('scenarios').hidden=!simulation;el('change').disabled=!simulation;el('change').textContent=rev?'再改第一件采集值':'试改一处原件';
 el('counts').innerHTML=[['测量行',a.doc.rows.length],['量具关联行',a.hits.length],['需追查件',a.items.length],['补证完成',done+'/'+t.length],['重开任务',t.filter(x=>x.status==='重开').length]].map(x=>'<div><small>'+x[0]+'</small><strong>'+x[1]+'</strong></div>').join('');
 const palette=['#395D65','#728B94','#A1AAAB','#B68E51','#A51F32'];
 el('bands').innerHTML=Object.values(a.counts).map((n,i)=>n?'<i style="flex:'+n+';background:'+palette[i]+'"></i>':'').join('');
 const pending=a.items.filter(x=>x.blocked),late=t.filter(x=>x.late);
 el('attention').innerHTML='<div class="'+(pending.length?'urgent':'ticket')+'">主管补证受阻 '+pending.length+' 件 · 逾期 '+late.length+' 项　'+(pending.length?'<button id="focus" class="compact">查看第一件受阻工件</button>':'仍需由授权人员签认')+'</div>';
 const held=pending.filter(p=>p.held);
 if(held.length)el('attention').innerHTML+='<div class="urgent">移出待确认 '+held.length+' 件 · 保留责任人和期限，禁止普通补证。'+(simulation?'<button id="restoreRows">试补回漏导行</button>':'')+'</div>';
 el('places').innerHTML=Object.entries(a.counts).map(([l,n],i)=>'<button data-loc="'+i+'" style="--place-color:'+palette[i]+'" class="'+(l===place?'primary':'')+'">'+l+'　<b>'+n+'</b></button>').join('');
 el('status').textContent=a.doc.rows.length+' 行中 '+a.unresolved.length+' 行不能排除，其中单位待核 '+a.unitRows.length+' 行。缺批件号 '+a.exception.length+' 行，孤立凭证组 '+a.orphan.length+'。未触发追查 '+a.excluded.length+' 件。';
 el('summary').innerHTML=rev?'<b>本次变更涉及 '+state.last.length+' 件，重开 '+state.series.at(-1).reopened+' 项</b>　其余记录按依赖保留。移出追查仍需人工确认。<details open><summary>查看新旧值和岗位</summary>'+diffText(state.last)+'</details>':'用右上角「试改一处原件」预览影响。去向不明的工件暂缓主管补证。';
 el('timeline').innerHTML=state.series.map((x,i)=>'<details><summary>第 '+(i+1)+' 版 → 第 '+(i+2)+' 版 · '+x.diff.length+' 件变化</summary>'+(x.intervals?'<p>区间 '+e(JSON.stringify(x.intervals[0]))+' → '+e(JSON.stringify(x.intervals[1]))+'</p>':'')+diffText(x.diff)+'</details>').join('')+'<p>显示每版前 30 件。完整原件与任务记录可下载。</p>';
 el('where').innerHTML=options(['所有去向',...Chain.locations],place);
 el('position').innerHTML=options(['全部岗位',...Chain.roles],role);
 el('progress').innerHTML=options(['全部进度','待处理','已补证','已退回','重开','已逾期'],progress);
 const filter=el('queryPart').value.trim().toLowerCase();filtered=t.filter(x=>(!filter||(x.lot+' / '+x.part).toLowerCase().includes(filter))&&(role==='全部岗位'||role===x.role)&&(progress==='全部进度'||progress===x.status||progress==='已逾期'&&x.late)&&(place==='所有去向'||x.place===place));
 if(pageNo*12>=filtered.length)pageNo=0;
 shown=filtered.slice(pageNo*12,pageNo*12+12);
 el('length').textContent=filtered.length+' 项　'+(pageNo+1)+' / '+Math.max(1,Math.ceil(filtered.length/12));
 el('grid').innerHTML='<table><thead><tr><th>件号 · 回查</th><th>去向</th><th>岗位</th><th>责任人</th><th>期限</th><th>状态</th></tr></thead><tbody>'+shown.map((x,i)=>'<tr><td><button data-pick="'+i+'" class="compact">'+e(x.part)+'</button><small> '+e(x.lot)+'</small></td>'+[x.place,x.role,x.owner||'未分派',x.due||'未定',x.status+(x.late?' · 逾期':'')].map(t=>'<td>'+e(t)+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
 [active,choice]=Handoff.choose(shown,a.items,active,choice);
 el('copy').textContent=Chain.report(state);el('alloc').disabled=role==='全部岗位'||!filtered.some(x=>x.status!=='已补证');
 el('handoff').hidden=!state.lastView;
 el('handoff').innerHTML=state.lastView?'<details><summary>核对本次重开与保留的岗位凭证 · '+state.lastView.redo+' 项重开</summary>'+compareText(state.lastView)+'<button id="prior">导出对照明细 CSV</button></details>':'';
 el('room').textContent='已变更 '+rev+' / 50 次。'+(dirty?'当前修改尚未导出。':'')+(rev>=45?'请保存交接包并准备分段归档。':'');
 el('change').disabled=!simulation||rev>=50;
 el('prev').disabled=!pageNo;el('next').disabled=(pageNo+1)*12>=filtered.length;
 detail()
}
function detail(){
 const a=state.a,p=a.items[active];
 shownId=p?.id??null;if(!p){el('detail').innerHTML='没有对应工件';return}
 let t=state.tasks.get(p.id);
 el('detail').innerHTML='<div class="row between"><h2>'+e(p.lot+' / '+p.part)+'</h2><span class="tag">'+p.scope+' · '+p.place+'</span></div><p>'+e(p.anomaly||p.sign)+'　'+['核对封存登记','请核实承运和拦截凭证','请核对签收及客户反馈','调回复验记录','先追查实物，暂缓主管补证'][Chain.locations.indexOf(p.place)]+'</p>'+table('原行 工位 采集值 原因',p.events.slice(0,20).map(x=>{const r=a.doc.rows[x.i-1];return [x.i,r.station,String(r.event)+' '+(x.unitMissing?'单位待核':r.eventUnit||r.unit),x.why]}))+'<h3>原件时间线</h3>'+table('序 表 状态 原件',p.history.slice(-24).map(y=>[y.seq,({stock:'库存',ship:'发运',return:'退货',repair:'返工',sign:'签批'})[y.table],y.state,y.id]))+'<h3>岗位与凭证</h3><select id="who">'+t.map((q,k)=>'<option value="'+k+'" '+(k===choice?'selected':shown.some(x=>x.id===p.id&&x.k===k)?'':'disabled')+'>'+Chain.roles[k]+' · '+e(q.status)+' · '+e(q.ref||'尚无引用')+'</option>').join('')+'</select><input id="receipt" placeholder="凭证编号或退回原因"><div class="row"><button id="done" class="primary">登记补证</button><button id="back">退回</button><button id="single">单件分派</button>'+(p.held?'<button id="retire">主管记录移出</button>':'')+'</div>'+(p.held?'<p>先从主管岗位核对责任人。用左侧代号和本页独立凭证编号记录移出。若为漏导，请补回原件。</p>':'')+'<small>分派使用左侧责任代号和期限。仅作本机记录，不代表授权签字。</small>';
 el('who').onchange=ev=>{choice=Number(ev.target.value);el('receipt').value=''}
}
function preview(data){
 if(state.series.length>=50)throw Error('已达到 50 次变更，请导出后分段归档');const next=Chain.retain(state.a,Chain.analyze(data));if(data.doc.id!==state.data.doc.id)throw Error('工单编号不同，请单独导入');
 const dif=Chain.compare(state.a,next);if(!dif.length&&JSON.stringify(state.data.alarms)===JSON.stringify(data.alarms))throw Error('本次未发现任务影响，可作为独立文件导入');
 staged=data;
 el('compare').innerHTML=compareText(Handoff.impact(state,dif));
 el('diff').innerHTML='<h2>影响 '+dif.length+' 件 · 确认后生效</h2><p>新增 '+dif.filter(x=>x.type==='新增').length+'，移出待确认 '+dif.filter(x=>x.type==='移出待确认').length+'。变更不代表放行。</p>'+diffText(dif);el('confirm').showModal()
}
for(const [id,fn]of [['where',x=>place=x],['position',x=>role=x],['progress',x=>progress=x]])el(id).onchange=x=>{fn(x.target.value);pageNo=0;draw()};
document.addEventListener('click',ev=>run(()=>{
 const btn=ev.target.closest('button');if(!btn)return;
 const u=btn.dataset,p=state.a.items[active],owner=el('owner').value,due=el('due').value;
 if(['back','done','single','retire'].includes(btn.id))Handoff.assertTarget(shown,p,choice,shownId);
 if(u.pick!=null){const x=shown[+u.pick];active=state.a.items.findIndex(p=>p.id===x.id);choice=x.k;detail();el('detail').scrollIntoView({block:'nearest'});return}
 if(u.loc!=null){el('queryPart').value='';place=Chain.locations[+u.loc];pageNo=0;progress='全部进度';role='全部岗位';active=state.a.items.findIndex(p=>p.place===place);draw();return}
 switch(btn.id){
   case 'omit':{
     if(!simulation)return;
     const x=structuredClone(state.data),lost=new Set(state.a.items.filter(p=>p.blocked&&!p.held).map(p=>p.id));
     if(!lost.size)throw Error('无可模拟的受阻工件，请先重置示例');
     x.doc.rows=x.doc.rows.filter(r=>!lost.has(JSON.stringify([r.lot,r.part])));return preview(x)
   }
   case 'restoreRows':{
     if(!simulation||!state.series.length)return;
     const x=structuredClone(state.data),missing=new Set(state.a.items.filter(z=>z.held).map(z=>z.id));
     if(!missing.size)throw Error('没有等待补回的记录');
     const rows=state.series[0].data.doc.rows.filter(z=>missing.has(JSON.stringify([z.lot,z.part])));
     x.doc.rows.push(...rows);return preview(x)
   }
   case 'retire':{
     if(choice!==3)throw Error('请选择主管岗位');
     if(!window.confirm('仅在台账确认移出且取得独立依据后登记。记录会保留在交班包和 8D 中，继续吗？'))return;
     Chain.retire(state,p.id,owner,el('receipt').value);touch();el('queryPart').value='';role='全部岗位';progress='全部进度';place='所有去向';active=0;pageNo=0;break
   }
   case 'focus':active=state.a.items.findIndex(x=>x.blocked);place=state.a.items[active].place;role='全部岗位';progress='全部进度';el('queryPart').value=state.a.items[active].part;pageNo=0;choice=3;break;
   case 'found':case 'more':case 'conflict':case 'revoke':{
     if(!simulation)return;
     const x=structuredClone(state.data);
     if(btn.id==='found')for(let item of x.stock.filter(g=>g.state==='去向不明')){
        if(!x.return.some(g=>g.id==='FND-'+item.part))x.return.push({...item,seq:6,id:'FND-'+item.part,state:'在库'})
     }
     if(btn.id==='more')x.alarms[0].to=552;
     if(btn.id==='conflict')x.stock[0].qty=2;
     if(btn.id==='revoke')x.sign[1].state='已撤回';
     return preview(x)
   }
   case 'change':{let x=structuredClone(state.data),r=x.doc.rows[0];r.event=r.event==='20.004'?'20.008':'20.004';return preview(x)}
   case 'confirmGo':Chain.revise(state,staged);touch();el('queryPart').value='';el('confirm').close();active=0;progress='全部进度';role='全部岗位';place='所有去向';pageNo=0;break;
   case 'reset':return swap(Chain.demo(sample),true);
   case 'pass':if(!el('sendCard').hidden)return saveAs('QC23-交班记录.txt',el('sendNotes').textContent);return;
   case 'prior':if(state.lastView)return saveAs('QC23-变更凭证.csv','\ufeff'+Handoff.csv(state.lastView));return;
   case 'prev':pageNo=Math.max(0,pageNo-1);break;
   case 'next':if((pageNo+1)*12<filtered.length)pageNo++;break;
   case 'alloc':Chain.change(state,s=>Chain.assign(s,filtered.filter(x=>x.status!=='已补证').map(x=>x.id),Chain.roles.indexOf(role),owner,due));touch();break;
   case 'single':Chain.change(state,s=>Chain.assign(s,[p.id],choice,owner,due));touch();break;
   case 'back':case 'done':Chain.change(state,s=>Chain.mark(s,p.id,choice,el('receipt').value,btn.id==='done'?'已补证':'已退回'));touch();break;
   case 'json':return download();
   case 'csv':return saveAs('QC23-岗位.csv','\ufeff'+Chain.csv(state));
   case 'raw':return saveAs('QC23-七表.json',JSON.stringify(state.data));
   case 'md':return saveAs('QC23-8D.md',Chain.report(state));
   case 'except':return saveAs('QC23-范围依据.json',JSON.stringify({alarms:state.data.alarms,excluded:state.a.excluded,missing:state.a.exception,orphan:state.a.orphan,items:state.a.items}));
   default:return
 }
 draw()
}));

async function importing(getNext){
 const serial=++request,token=epoch,op=el('import').value;
 try{
   const next=await getNext(op);
   if(serial!==request)return;
   if(epoch!==token||op!==el('import').value)throw Error('操作中工单或导入方式已变化，请重新选择文件');
   el('note').textContent='';
   if(op==='diff')return preview(next);
   if(swap(['resume','receive'].includes(op)?next:Chain.initial(next),false)){
     if(op==='receive'){el('checkcode').value='';el('note').textContent='文件与所给记录一致。两者都旧也能匹配，请核对交班台账最新改派及签发人。'}
     if(op==='resume')el('note').textContent='本机恢复完成，未比对交班记录，可能是旧版本。'
   }
 }catch(x){if(serial===request)el('note').textContent=x.message}
}
el('file').onchange=ev=>{
 const f=ev.target.files[0],tag=el('checkcode').value;if(!f)return;ev.target.value='';
 return importing(async op=>{
   if(f.size>96000000)throw Error('文件超过 96 MB');
   const x=JSON.parse((await f.text()).replace(/^\ufeff/,''));
   if(op==='receive'){const q=await Shift.receive(x,tag);if(tag!==el('checkcode').value)throw Error('核对值已变化，请重新选择文件');return q}
   return op==='resume'?await Handoff.read(x):x
 })
};
el('csvIn').onchange=ev=>{
 const files=Array.from(ev.target.files),id=el('batchId').value;ev.target.value='';
 return importing(async op=>{
   if(['resume','receive'].includes(op))throw Error('交接包只能选 JSON');
   if(files.length!==7||files.reduce((a,f)=>a+f.size,0)>64000000)throw Error('请选择完整七张表，合计不超过 64 MB');
   const raw=Object.fromEntries(await Promise.all(files.map(async f=>[f.name.toLowerCase().replace(/\.csv$/,''),await f.text()])));
   return Exchange.load(raw,id)
 })
};
el('queryPart').oninput=()=>{pageNo=0;draw()};
draw();

el('verifyLocal').onchange=async ev=>{
 const file=ev.target.files[0];ev.target.value='';if(!file)return;
 const when=epoch;
 try{
  if(file.size>96000000||file.size<50)throw Error('请选当前版本的交接文件');
  const raw=await file.text();
  if(await Handoff.wrap(state)!==raw||epoch!==when)throw Error('内容不是当前交接版本。请保留当前页并重新保存。');
  dirty=false;el('verifySaved').hidden=true;el('room').textContent='本机文件与当前版本逐字节一致，可交接。';
  el('note').textContent='文件核对成功，实际处置仍需核签。'
 }catch(e){el('note').textContent=e.message}
};

let rehearsal=null,elapsed=0,actions=[];
el('beginDrill').onclick=async()=>{
 el('beginDrill').disabled=true;
 try{
  rehearsal=await Shift.drill(sample);actions=[];elapsed=performance.now();
  el('drillNotice').textContent=rehearsal.statement;
  el('wrongDrill').disabled=el('rightDrill').disabled=false;
  el('exportDrill').disabled=true;el('outcome').textContent='准备完成，请先尝试 A 包。';
 }catch(x){el('outcome').textContent=x.message}finally{el('beginDrill').disabled=false}
};
for(const [i,k]of ['wrongDrill','rightDrill'].entries())el(k).onclick=async()=>{
 const now=rehearsal;if(!now)return;
 let message,accepted=false;
 try{
   const trial=await Shift.receive(now.files[i],now.code);
   const jobs=Chain.tasks(trial).filter(t=>t.status==='重开');
   accepted=true;message='与交班记录相符。'+jobs[0].part+' 的 '+jobs.map(t=>t.role+' '+t.owner).join('、')+' 需重新核对。'
 }catch(x){message=x.message}
 if(now!==rehearsal)return;
 actions.push({package:i?'B':'A',elapsedSeconds:+((performance.now()-elapsed)/1000).toFixed(2),accepted,message});
 el('outcome').innerHTML=table('包 从开始算起 判断 核对说明',actions.slice(-6).map(r=>[r.package,r.elapsedSeconds+' 秒',r.accepted?'版本符合':'未接收',r.message]));
 el('exportDrill').disabled=false
};
el('exportDrill').onclick=()=>saveAs('模拟接班记录.json',JSON.stringify({simulated:true,humanSavings:null,actions},null,2));
if(typeof location!=='undefined'&&location.hash==='#drill'){el('drill').open=true;el('drill').scrollIntoView()}
