const header='单号,序号,下限mm,上限mm,实测mm',methods=['纸笔或计算器','表格软件及既有公式','现有检验软件'],opinions=['已逐单核对，流程可比','中断或工具差异影响可比性','判据与现场不一致或存在争议']
const idAt=i=>'P'+String(i+1).padStart(2,'0'),fmt=x=>(x/1000).toFixed(2),median=a=>{let b=a.slice().sort((x,y)=>x-y);return (b[Math.floor((b.length-1)/2)]+b[Math.floor(b.length/2)])/2}
async function prepare(raw,n){
 check([6,30].includes(n)&&raw.length<3000000,'请选择 6 或 30 单，表格限 300 万字符')
 let [h,...data]=raw.trim().split(/\r?\n/),sep=h.includes('\t')?'\t':','
 check(h.split(sep).join(',')===header,'请保留完整的五列表头。首列为单号。')
 let slots=Array.from({length:n},()=>[]),last=0
 for(let row of data.filter(Boolean)){
  let [id,...fields]=row.split(sep);if(id===idAt(last+1))last++
  check(last<n&&id===idAt(last)&&fields.length===4,'单号须从 P01 连续分组，且每行有五列')
  slots[last].push(fields.join(','))
 }
 let items=[],seen=new Set()
 for(let [i,lines] of slots.entries()){
  let id=idAt(i);check(lines.length,id+' 缺少数据')
  try{
   let {rows,canon}=parse(header.slice(3)+'\n'+lines.join('\n'))
   let sha=await fingerprint(canon);check(!seen.has(sha),'内容与前单完全相同，请复核是否重复取单')
   seen.add(sha);items.push({id,rows,sha})
  }catch(e){throw Error(id+' · '+e.message)}
 }
 return items
}
function task(items,k){
 let n=items.length,who=k<n?'A':'B',i=k<n?k:2*n-k-1
 return {...items[i],who,auto:who!==(n===6?'ABBABA':plan)[i]}
}
function validate(items,s){
 let n=items.length
 check(s.version==='visit-1'&&s.n===n&&methods.includes(s.base)&&Number.isInteger(s.restores)&&s.restores>=0&&Array.isArray(s.logs)&&s.logs.length<=2*n,'记录格式或分组错误')
 check(JSON.stringify(items.map(t=>t.sha))===JSON.stringify(s.sources),'原表内容或顺序有变化')
 let end=0
 for(let [k,l] of s.logs.entries()){
  let t=task(items,k)
  check(l.id===t.id&&l.who===t.who&&l.auto===t.auto,'任务顺序或人员有误')
  check([l.wall,l.end,l.ms,l.switches].every(Number.isSafeInteger)&&l.wall>=end&&l.wall>0&&l.end>l.wall&&l.ms>0&&l.switches>=0&&Math.abs(l.end-l.wall-l.ms)<=500,'检测到计时异常，请保留原记录复盘')
  check(Array.isArray(l.ans)&&l.ans.length===6&&l.ans.every(x=>typeof x==='string')&&l.ans.slice(0,3).every(x=>/^\d{1,3}$/.test(x)&&Number(x)<=500)&&Number(l.ans[0])>0&&/^[a-zA-Z0-9_-]{1,24}$/.test(l.ans[3])&&dec(mm(l.ans[4]))===l.ans[4]&&['隔离核查','边界复测','常规复核'].includes(l.ans[5]),'记录中的答案不完整')
  end=l.end
 }
 if(s.review!==null)check(s.logs.length===2*n&&opinions.includes(s.review.opinion)&&Number.isInteger(s.review.cost)&&s.review.cost>=0&&s.review.cost<=86400&&s.review.witness===true,'复核信息不全')
}
function summarize(items,s){
 validate(items,s);check(s.review,'请独立复核全部工单')
 const pairs=items.map((c,i)=>{
  let truth=fill(c.rows),a=s.logs[i],b=s.logs[s.n*2-i-1]
  if(a.auto)[a,b]=[b,a]
  const score=l=>({ms:l.ms,errors:truth.filter((v,j)=>v!==l.ans[j]).length,risk:truth[5]==='隔离核查'&&l.ans[5]!=='隔离核查'})
  return {id:c.id,before:score(a),after:score(b),delta:a.ms-b.ms,manual:a.who}
 })
 let total=fn=>pairs.reduce((v,x)=>v+Number(fn(x)),0),d=pairs.map(x=>x.delta).sort((a,b)=>a-b)
 let measure=k=>({median:median(pairs.map(x=>x[k].ms)),ms:total(x=>x[k].ms),wrong:total(x=>x[k].errors>0),errors:total(x=>x[k].errors),risk:total(x=>x[k].risk)})
 let before=measure('before'),after=measure('after'),net=before.ms-after.ms-s.review.cost*1000,added=total(x=>!x.before.errors&&x.after.errors>0)
 let flags=s.logs.filter(l=>l.ms<1000||l.ms>3600000).length,sw=s.logs.reduce((a,x)=>a+x.switches,0)
 let floor=Math.min(...['A','B'].map(w=>median(pairs.filter(x=>x.manual===w).map(x=>x.delta))))
 let issues=[]
 if(s.n===6)issues.push('仅六对试用')
 if(s.review.opinion!==opinions[0])issues.push('复核存疑')
 if(flags||s.restores)issues.push('中断或极端用时')
 if(added||after.risk||after.errors>before.errors)issues.push('出现质量风险')
 if(net<=0||floor<=0||s.n===30&&d[9]<=0)issues.push('未显示一致的时间收益')
 if(!items.some(c=>fill(c.rows)[5]==='隔离核查'))issues.push('样本未覆盖超差')
 return {pairs,brief:{format:'visit-summary-1',scope:'尺寸核对任务的本机记录，未经本软件认证。不得推算整单人工收益。',count:s.n,base:s.base,before,after,pairedMedianMs:median(d),netMs:net,extraSeconds:s.review.cost,faster:total(x=>x.delta>0),newWrong:added,flags,switches:sw,restores:s.restores,opinion:s.review.opinion,issues,verdict:issues.length?'仅报告观察值，不能据此认定节工':'本批出现提速信号，仍需厂方签认并复测'}}
}
let items=[],state,practice=false,busy=false,t0,wall,sw,timer
function page(id){for(let a of ['setup','ready','work','review','result'])$(a).hidden=a!==id;window.scrollTo(0,0)}
function download(name,data){
 let url=URL.createObjectURL(new Blob([typeof data==='string'?data:JSON.stringify(data,null,2)],{type:typeof data==='string'?'text/csv':'application/json'})),a=document.createElement('a')
 a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)
}
$('tmpl').onclick=()=>download('visit.csv','\ufeff'+header+'\r\n')
$('file').onchange=async()=>{
 try{let f=$('file').files[0];check(f&&f.size<5000000,'请选择小于 5 MB 的文件');$('src').value=await f.text();$('err').textContent=''}
 catch(e){$('err').textContent=e.message}
}
async function boot(restore){
 let out=$(restore?'resErr':'err');out.textContent=''
 $('manualDemo').disabled=$('demo').disabled=$('load').disabled=$('resume').disabled=true
 try{
  check($('permit').checked,'请先确认厂方授权与取样条件')
  let raw=$('src').value,base=$('baseline').value,n=Number($('size').value)
  if(!restore)check(methods.includes(base),'请选择现场正在使用的工具')
  let imported
  if(restore){let f=$('restore').files[0];check(f&&f.size<500000,'请选择厂内明细或进度文件');imported=JSON.parse(await f.text());n=imported.n}
  let dataset=await prepare(raw,n)
  let s=imported||{version:'visit-1',n,base,logs:[],sources:dataset.map(x=>x.sha),review:null,restores:0}
  validate(dataset,s)
  if(restore&&!s.review&&s.logs.length<2*n)s.restores++
  items=dataset;state=s;practice=false;$('src').value='';$('file').value=''
  if(s.review)showReport();else advance()
 }catch(e){out.textContent=e.message}
 finally{$('manualDemo').disabled=$('demo').disabled=$('load').disabled=$('resume').disabled=false}
}
$('load').onclick=()=>boot(false);$('resume').onclick=()=>boot(true)
function advance(){
 let k=state.logs.length,n=items.length
 if(k===n*2){reviewPage();return}
 let t=task(items,k);page('ready')
 $('stage').textContent='操作者 '+t.who+'　·　第 '+(k%n+1)+' / '+n+' 单'
 $('bar').max=2*n;$('bar').value=k
 $('summary').textContent=t.id+'　'+(t.auto?'核对自动预填并修正':'使用日常工具核对后填写')+'　·　'+state.base
 $('pass').textContent=k===n?'请 A 离开工位，清理临时草稿，交给 B 独立操作。请勿关闭本页。':'确认上一单已收起。点击下方按钮才会显示数据并开始计时。'
 $('checkpoint').disabled=!k
}
function begin(t){
 if(busy)return
 page('work');$('answer').reset();$('warn').textContent='';$('mode').textContent=(practice?'练习':t.who+' · '+t.id)+'　'+(t.auto?'核对自动预填并修正':'使用原工具核对后填写')
 $('list').replaceChildren()
 for(let row of t.rows){let r=$('list').insertRow();for(let v of row)r.insertCell().textContent=v}
 $('scroller').scrollTop=0;$('counter').textContent='0.0 s';sw=0;wall=Date.now();t0=performance.now();busy=true
 if(t.auto)fill(t.rows).forEach((v,i)=>$(keys[i]).value=v)
 timer=setInterval(()=>{$('counter').textContent=((performance.now()-t0)/1000).toFixed(1)+' s'},150)
}
$('go').onclick=()=>begin(task(items,state.logs.length))
const sample={auto:true,rows:parse('序号,下限mm,上限mm,实测mm\nA01,19.95,20.05,20.00\nA02,19.95,20.05,20.05\nA03,19.95,20.05,20.08').rows}
$('manualDemo').onclick=()=>{practice=true;begin({...sample,auto:false})}
$('demo').onclick=()=>{practice=true;begin(sample)}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&busy)sw++})
$('answer').onsubmit=e=>{
 e.preventDefault();if(!busy)return
 let ans=keys.map(k=>$(k).value)
 try{check(/^[a-zA-Z0-9_-]{1,24}$/.test(ans[3]),'请检查最大超差点');ans[4]=dec(mm(ans[4]));for(let j=0;j<3;j++)ans[j]=String(Number(ans[j]))}
 catch(err){$('warn').textContent=err.message;return}
 let ms=Math.round(performance.now()-t0),end=Date.now()
 clearInterval(timer);busy=false;$('list').replaceChildren();$('answer').reset()
 if(practice){page('setup');$('demoResult').textContent='练习答案　'+fill(sample.rows).join(' / ')+'\n您的填写　'+ans.join(' / ');practice=false;return}
 let {who,auto,id}=task(items,state.logs.length)
 state.logs.push({id,who,auto,wall,end,ms,switches:sw,ans})
 advance()
}
function reviewPage(){
 page('review')
 $('auditRows').textContent=items.map((c,i)=>{
  let u=state.logs[i].ans,v=state.logs[items.length*2-i-1].ans
  if(crypto.getRandomValues(new Uint8Array(1))[0]%2)[u,v]=[v,u]
  return c.id+' 　测点 / 下限 / 上限 / 实测\n'+c.rows.map(r=>r.join('   ')).join('\n')+'\n① '+u.join(' / ')+'\n② '+v.join(' / ')+'\n'
 }).join('\n')
}
$('finish').onclick=()=>{
 try{
  let cost=$('cost').value
  check(/^\d{1,5}$/.test(cost)&&Number(cost)<=86400&&$('quality').value&&$('witness').checked,'请核对额外时间、可比性及见证信息')
  let s={...state,review:{cost:Number(cost),opinion:$('quality').value,witness:true}}
  validate(items,s);state=s;showReport()
 }catch(err){$('rerr').textContent=err.message}
}
function showReport(){
 let {pairs,brief:b}=summarize(items,state);page('result')
 $('heading').textContent=b.count===6?'六对流程试用 · 探索记录':'三十对尺寸核对 · 厂内待签认'
 $('scope').textContent='原工具为'+b.base+'，'+b.faster+' / '+b.count+' 单辅助更快。'+b.opinion+'。'
 $('metrics').replaceChildren()
 for(let [title,value] of [['原流程中位秒',b.before.median],['辅助中位秒',b.after.median],['逐单差值中位秒',b.pairedMedianMs],['合计净差秒',b.netMs]]){
  let div=document.createElement('div'),num=document.createElement('b');div.textContent=title;num.textContent=fmt(value);div.append(num);$('metrics').append(div)
 }
 $('conclusion').textContent=b.verdict+'。'+(b.issues.length?b.issues.join('、')+'。':'')+'合计净差为原流程 '+fmt(b.before.ms)+' 秒减辅助 '+fmt(b.after.ms)+' 秒，再扣额外 '+b.extraSeconds+' 秒。'
 $('qualityLine').textContent='错单 '+b.before.wrong+' → '+b.after.wrong+'，错项 '+b.before.errors+' → '+b.after.errors+'，新增错单 '+b.newWrong+'，超差未建议隔离 '+b.before.risk+' → '+b.after.risk+'。'
 $('detail').textContent='合计切页 '+b.switches+' 次，极端用时 '+b.flags+' 条，中断恢复 '+b.restores+' 次。复核人须区分正常工具切换与非工作中断。'
 $('pairs').replaceChildren();let scale=Math.max(1,...pairs.map(x=>Math.abs(x.delta)))
 for(let p of pairs){
  let r=$('pairs').insertRow()
  for(let v of [p.id,fmt(p.before.ms),fmt(p.after.ms),fmt(p.delta)])r.insertCell().textContent=v
  let z=document.createElement('div'),bar=document.createElement('i');z.className='zero';bar.className=p.delta<0?'neg':'';bar.style.width=Math.abs(p.delta)*50/scale+'%';bar.style.left=50+Math.min(0,p.delta*50/scale)+'%';z.append(bar);r.insertCell().append(z)
  r.insertCell().textContent=p.before.errors+' / '+p.after.errors
 }
 $('stamp').textContent='核验时请比对厂内明细编号。'
 fingerprint(JSON.stringify(state)).then(h=>$('stamp').textContent='厂内明细摘要前 20 位　'+h.slice(0,20))
 $('brief').onclick=()=>download('summary-'+b.count+'.json',b)
}
$('checkpoint').onclick=$('backup').onclick=$('raw').onclick=()=>download('private-visit-'+state.logs.length+'.json',state)
$('print').onclick=()=>window.print()
window.onbeforeunload=e=>{if(state&&!state.review){e.preventDefault();e.returnValue=true}}

