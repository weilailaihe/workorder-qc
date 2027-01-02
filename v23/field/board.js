let queue,itemNo=0,historyFilter=false;
function handoff(){
 const items=queue.items,item=items[itemNo],unknown=queue.unknown;
 let s='<div class="body stack"><div class="row between"><h2>逐件交接</h2><span class="tag">人工记录 · 不放行</span></div><p>按批号和件号合并，共 <b>'+items.length+' 件</b>，关联 '+items.reduce((n,x)=>n+x.lines.length,0)+' 行。另有 '+unknown.length+' 行待查。每件单独补证，不沿用其他件的签批。</p><div class="row"><button class="primary" id="parts">导出逐件清单 CSV</button><button id="packet">保存记录 JSON</button><button id="fullcsv">导出测量表</button></div><small>先保存 JSON，再导入可恢复交接历史。记录可编辑，不作身份认证。当前记录仅在本机内存中，未执行真实派单。</small>';
 if(unknown.length)s+='<div class="callout">待查行 '+unknown.slice(0,12).join('、')+(unknown.length>12?' 等':'')+'。先核对量具、时间和批件号。全部行号可下载。</div>';
 if(item){
   s+='<label>选择批次和件号<select id="pickItem">'+items.map((x,i)=>'<option value="'+i+'" '+(i===itemNo?'selected':'')+'>'+esc(x.lot+' / '+x.part)+'　·　'+x.lines.length+' 行　·　'+x.states.filter(a=>a==='已补证').length+'/'+x.states.filter(a=>a!=='不涉及').length+' 已补证</option>').join('')+'</select></label>';
   if(item.certificate)s+='<div class="callout"><b>待核凭证　'+esc(item.certificate.source)+' · '+esc(item.certificate.kind)+'</b><br>'+esc(item.certificate.reason)+'。请登记新凭证及岗位代号。原记录完整保留。</div>';
   s+='<div class="row">原始测量行 '+item.lines.slice(0,120).map(n=>'<button class="compact" data-row="'+n+'">#'+n+' · '+esc(order.rows[n-1].point)+'</button>').join('')+'</div><p>'+item.events.slice(0,12).map(esc).join('　')+'</p>';
   s+='<div class="split"><label>岗位与任务<select id="job">'+Flow.jobs.map((x,k)=>'<option value="'+k+'" '+(item.states[k]==='不涉及'?'disabled':'')+'>'+x+' / '+item.states[k]+'</option>').join('')+'</select></label><label>处理人代号<input id="actor" maxlength="40" placeholder="例如 Q07"></label><label>补证期限<input id="due" type="date"></label><label>原件编号或退回原因<input id="refNo" maxlength="180" placeholder="逐件引用，含原件行号"></label></div><div class="row"><button data-mark="待补证">分派待办</button><button class="primary" data-mark="已补证">登记补证</button><button data-mark="退回">退回</button><button data-mark="重开">重开</button></div><p id="notice" class="warn" role="status"></p>';
   s+='<small>上游变更会重开主管复核。客户让步无法代替整改验证。此处填写的代号不代表身份认证。</small>';
 }
 if(queue.log.length)s+='<h3>交接历史 · 最近 30 条</h3>'+table(['序','件号','岗位','代号','变更','依据','期限'],queue.log.slice(-30).reverse().map(x=>[x.seq,x.lot+'/'+x.part,x.job,x.operator,x.from+' → '+x.status,x.evidence,x.deadline]));
 return s+'</div>'
}
document.addEventListener('change',e=>{if(e.target.id==='pickItem'){itemNo=+e.target.value;paint()}});
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.id==='parts')download('QC23-handoff.csv','\ufeff'+Flow.sheet(queue),'text/csv');
 if(b.dataset.mark){
   try{Flow.change(queue,itemNo,+$('job').value,b.dataset.mark,$('actor').value,$('refNo').value,$('due').value);paint();$('notice').textContent='已记录第 '+queue.log.length+' 条变更，请及时导出保存。'}
   catch(x){$('notice').textContent=x.message}
 }
 if(b.dataset.row){
    const i=+b.dataset.row;only=false;page=Math.floor((i-1)/100);tab=1;paint();
    const tr=document.querySelectorAll('#left tbody tr')[(i-1)%100];
    if(tr){tr.style.outline='3px solid #ad1e32';tr.scrollIntoView({block:'center'})}
 }
});
