function advisory(d,el){
 let box=document.createElement('div');box.className='ai';let h=el.querySelector('h3');if(!h)return;h.before(box)
 box.innerHTML='<h3>相似工单与原因分析</h3><small>按领域同义词与词组向量检索。数值为相似度。'+(d.demo?'包含模拟案例。':'只查同库已完成的自填工单。')+'</small><div class=tools><input aria-label="检索历史" placeholder="试试：料箱搬运后有擦痕" maxlength=200><button>检索</button></div><div class=matches></div><div class=answer></div><div class=tools id=ask></div>'
 const find=async()=>{let m=box.querySelector('.matches');try{let a=await(await fetch('/api/'+d.id+'/related?q='+encodeURIComponent(box.querySelector('input').value))).json();m.innerHTML=a.map(x=>'<p><b>'+esc(x.id)+'　'+x.score.toFixed(2)+'</b>　'+esc(x.excerpt)+'<br><small>匹配概念　'+esc(x.matched.join('、')||'相同词组')+'</small></p>').join('')||'<p>没有足够近似的已复检案例。</p>'}catch{m.textContent='检索暂不可用'}}
 box.querySelector('button').onclick=find;find()
 let a=box.querySelector('.answer'),t=box.querySelector('#ask')
 function paint(v){
 let x=v.data,l=v.trace
 a.innerHTML='<h3>模型建议 · 需人工确认</h3><small>'+esc(l.gateway)+'　'+esc(l.model)+'　请求尾号 '+esc(l.request_id)+'　'+esc(l.usage.total_tokens||'—')+' tokens</small><p>'+esc(v.question)+'</p><blockquote>'+esc(x.answer)+'</blockquote>'+[1,2].map(i=>'<h4>假设 '+i+'　'+esc(x['cause'+i])+'</h4><p>如何核对　'+esc(x['test'+i])+'</p>').join('')+'<p>参考工单　'+esc(x.refs.join('、')||'无')+'</p><p><b>整改审查　</b>'+esc(x.critique)+'</p><details open><summary>本单 8D 建议稿</summary>'+Array.from({length:8},(_,i)=>'<p><b>D'+(i+1)+'</b>　'+esc(x['D'+(i+1)])+'</p>').join('')+'</details><button class=tools>下载本轮建议与调用摘要</button>'
 a.querySelector('button').onclick=()=>{let blob=new Blob(['\ufeff'+['8D 建议稿，仅供复核',d.batch,v.question,x.answer,...Array.from({length:8},(_,i)=>'D'+(i+1)+' '+x['D'+(i+1)]),x.critique,JSON.stringify(v.trace)].join('\n')],{type:'text/plain'}),link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download='QC-'+d.id+'-8D.txt';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)}
 }
 if(d.advice?.length){paint(d.advice.at(-1));let sel=document.createElement('select');sel.setAttribute('aria-label','分析历史');d.advice.forEach((v,i)=>sel.add(new Option('第 '+(i+1)+' 轮　'+v.question.slice(0,22),i)));a.before(sel);sel.selectedIndex=d.advice.length-1;sel.onchange=()=>paint(d.advice[sel.selectedIndex])}
 if(d.done||!ready){t.innerHTML=d.done?'已结案，建议已冻结。':'未启用在线模型。<a href="/replay">查看已脱敏的真实调用演示</a>';return}
 t.innerHTML='<textarea rows=2 maxlength=360 placeholder="输入追问或拟议整改，如只培训操作员够吗？"></textarea><button>预览发给模型的材料</button><div hidden><pre></pre><small>仅发送上述脱敏文字。请确认无敏感内容，调用会消耗额度。</small><br><button class=primary>确认发送</button></div><output></output>'
 let [preview,send]=t.querySelectorAll('button'),q=t.querySelector('textarea'),area=t.querySelector('div'),msg=t.querySelector('output'),ticket
 send.textContent='确认发送至'+provider+'并生成 8D 建议'
 q.oninput=()=>{area.hidden=true;ticket=null}
 async function run(first){let text=q.value;msg.textContent='处理中…';preview.disabled=send.disabled=q.disabled=true
 try{let r=await fetch('/api/'+d.id+'/advisor',{method:'POST',headers:{'X-QC':'1'},body:new URLSearchParams(first?{preview:1,question:text}:{question:text,consent:'yes',previewed:ticket})})
 if(!r.ok)throw Error('材料变更或模型不可用，请重新预览。未更改工单。')
 let x=await r.json();if(first){ticket=x.ticket;area.hidden=false;area.querySelector('pre').textContent=JSON.stringify(x.material,null,2)}
 else if(active===d.id)await load(d.id);msg.textContent=''
 }catch(e){msg.textContent=e.message;area.hidden=true}finally{preview.disabled=send.disabled=q.disabled=false}}
 preview.onclick=()=>run(true);send.onclick=()=>run(false)
}
