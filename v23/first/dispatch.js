'use strict';
const el=id=>document.getElementById(id),e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const options=(list,value)=>list.map(a=>'<option '+(a===value?'selected':'')+'>'+e(a)+'</option>').join('');
const table=(headers,rows)=>'<div class="scroll"><table><thead><tr>'+headers.split(' ').map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(t=>'<td>'+e(t)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
function saveAs(name,text){let l=document.createElement('a');l.href=URL.createObjectURL(new Blob([text]));l.download=name;l.click();setTimeout(()=>URL.revokeObjectURL(l.href),3000)}
let state=Chain.demo(sample),active=0,role='全部岗位',progress='全部进度',place='所有去向',pageNo=0,staged=null,simulation=true;
let filtered,shown,choice=0;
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
 el('places').innerHTML=Object.entries(a.counts).map(([l,n],i)=>'<button data-loc="'+i+'" style="--place-color:'+palette[i]+'" class="'+(l===place?'primary':'')+'">'+l+'　<b>'+n+'</b></button>').join('');
 el('status').textContent=a.doc.rows.length+' 行中 '+a.doubts.length+' 行不能排除。缺批件号 '+a.exception.length+' 行，孤立凭证组 '+a.orphan.length+'。未触发追查 '+a.excluded.length+' 件。';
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
 el('copy').textContent=Chain.report(state);el('alloc').disabled=role==='全部岗位';
 detail()
}
function detail(){
 const a=state.a,p=a.items[active];
 if(!p){el('detail').innerHTML='没有对应工件';return}
 let t=state.tasks.get(p.id);
 el('detail').innerHTML='<div class="row between"><h2>'+e(p.lot+' / '+p.part)+'</h2><span class="tag">'+p.scope+' · '+p.place+'</span></div><p>'+e(p.anomaly||p.sign)+'　'+['核对封存登记','请核实承运和拦截凭证','请核对签收及客户反馈','调回复验记录','先追查实物，暂缓主管补证'][Chain.locations.indexOf(p.place)]+'</p>'+table('原行 工位 采集值 原因',p.events.slice(0,20).map(x=>{const r=a.doc.rows[x.i-1];return [x.i,r.station,String(r.event)+' '+(r.eventUnit||r.unit),x.why]}))+'<h3>原件时间线</h3>'+table('序 表 状态 原件',p.history.slice(-24).map(y=>[y.seq,({stock:'库存',ship:'发运',return:'退货',repair:'返工',sign:'签批'})[y.table],y.state,y.id]))+'<h3>岗位与凭证</h3><select id="who">'+t.map((q,k)=>'<option value="'+k+'" '+(k===choice?'selected':'')+'>'+Chain.roles[k]+' · '+e(q.status)+' · '+e(q.ref||'尚无引用')+'</option>').join('')+'</select><input id="receipt" placeholder="凭证编号或退回原因"><div class="row"><button id="done" class="primary">登记补证</button><button id="back">退回</button><button id="single">单件分派</button></div><small>分派使用左侧责任代号和期限。仅作本机记录，不代表授权签字。</small>';
 el('who').onchange=ev=>choice=Number(ev.target.value)
}
function preview(data){
 const next=Chain.analyze(data);if(data.doc.id!==state.data.doc.id)throw Error('工单编号不同，请单独导入');
 const dif=Chain.compare(state.a,next);if(!dif.length&&JSON.stringify(state.data.alarms)===JSON.stringify(data.alarms))throw Error('本次未发现任务影响，可作为独立文件导入');
 staged=data;
 el('diff').innerHTML='<h2>影响 '+dif.length+' 件 · 确认后生效</h2><p>新增 '+dif.filter(x=>x.type==='新增').length+'，移出 '+dif.filter(x=>x.type==='移出待确认').length+'。变更不代表放行。</p>'+diffText(dif);el('confirm').showModal()
}
for(const [id,fn]of [['where',x=>place=x],['position',x=>role=x],['progress',x=>progress=x]])el(id).onchange=x=>{fn(x.target.value);pageNo=0;draw()};
document.addEventListener('click',ev=>run(()=>{
 const btn=ev.target.closest('button');if(!btn)return;
 const u=btn.dataset,p=state.a.items[active],owner=el('owner').value,due=el('due').value;
 if(u.pick!=null){const x=shown[+u.pick];active=state.a.items.findIndex(p=>p.id===x.id);choice=x.k;detail();el('detail').scrollIntoView({block:'nearest'});return}
 if(u.loc!=null){el('queryPart').value='';place=Chain.locations[+u.loc];pageNo=0;progress='全部进度';role='全部岗位';active=state.a.items.findIndex(p=>p.place===place);draw();return}
 switch(btn.id){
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
   case 'confirmGo':el('queryPart').value='';Chain.revise(state,staged);el('confirm').close();active=0;progress='全部进度';role='全部岗位';place='所有去向';pageNo=0;break;
   case 'reset':el('queryPart').value='';state=Chain.demo(sample);simulation=true;active=pageNo=choice=0;progress='全部进度';role='全部岗位';place='所有去向';break;
   case 'prev':pageNo=Math.max(0,pageNo-1);break;
   case 'next':if((pageNo+1)*12<filtered.length)pageNo++;break;
   case 'alloc':Chain.assign(state,filtered.filter(x=>x.status!=='已补证').map(x=>x.id),Chain.roles.indexOf(role),owner,due);break;
   case 'single':Chain.assign(state,[p.id],choice,owner,due);break;
   case 'back':case 'done':Chain.mark(state,p.id,choice,el('receipt').value,btn.id==='done'?'已补证':'已退回');break;
   case 'json':return saveAs('QC23-交接.json',Chain.packet(state));
   case 'csv':return saveAs('QC23-岗位.csv','\ufeff'+Chain.csv(state));
   case 'raw':return saveAs('QC23-七表.json',JSON.stringify(state.data));
   case 'md':return saveAs('QC23-8D.md',Chain.report(state));
   case 'except':return saveAs('QC23-范围依据.json',JSON.stringify({alarms:state.data.alarms,excluded:state.a.excluded,missing:state.a.exception,orphan:state.a.orphan,items:state.a.items}));
   default:return
 }
 draw()
}));
el('file').onchange=async ev=>{
 const f=ev.target.files[0];if(!f)return;ev.target.value='';
 if(f.size>96000000){el('note').textContent='文件超过 96 MB';return}
 const s=await f.text();run(()=>{
  let x=JSON.parse(s.replace(/^\ufeff/,'')),op=el('import').value;
  if(op==='diff')return preview(x);
  state=op==='resume'?Chain.restore(x):Chain.initial(x);simulation=false;active=pageNo=choice=0;place='所有去向';role='全部岗位';progress='全部进度';draw()
 })
};
draw()

el('csvIn').onchange=async ev=>{
 const files=Array.from(ev.target.files);ev.target.value='';
 if(files.length!==7||files.reduce((a,f)=>a+f.size,0)>64000000){el('note').textContent='请选择完整七张表，合计不超过 64 MB';return}
 const raw=Object.fromEntries(await Promise.all(files.map(async f=>[f.name.toLowerCase().replace(/\.csv$/,''),await f.text()])));
 run(()=>{
   const x=Exchange.load(raw,el('batchId').value);
   if(el('import').value==='diff')return preview(x);
   if(el('import').value!=='new')throw Error('恢复交接包只能选 JSON');
   state=Chain.initial(x);simulation=false;active=pageNo=choice=0;place='所有去向';role='全部岗位';progress='全部进度';draw()
 })
};

el('queryPart').oninput=()=>{pageNo=0;draw()};
