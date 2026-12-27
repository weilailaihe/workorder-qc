/* Public demo. Model outputs are frozen; all edits stay in this browser. */
(()=>{
let book,bench,idx=0,mode=0,serial=0,attack=false;
const read=async file=>{let res=await fetch(file,{signal:AbortSignal.timeout(16000)});if(!res.ok)throw Error('资料尚未加载');return res.json()};
const block=(name,body)=>'<article><h2>'+esc(name)+'</h2>'+body+'</article>';
const note=s=>'<p class="muted">'+esc(s)+'</p>';
const fact=(n,s,b=false)=>'<div class="fact '+(b?'fault':'')+'"><b>'+esc(n)+'</b><span>'+esc(s)+'</span></div>';
const btn=(k,s,p=false)=>'<button id="'+k+'" class="'+(p?'primary':'')+'">'+esc(s)+'</button>';
const warn=s=>'<div class="hold4">'+esc(s)+'</div>';
const fill=(a,b)=>html('caseView',a+b);
const cases=['事实核对','原因假设','8D 草稿','初稿审查','矛盾复核'];
const options=a=>a.map((v,i)=>'<option value="'+i+'">'+esc(v)+'</option>').join('');
const steps4=['责任','事实','遏制','假设','纠正','验证','预防','审核'];
function explain(c,a,b){
 fill(block('01　检验员核对原始证据',c.facts.map((v,i)=>fact('F'+(i+1),v)).join('')+
 warn('临时建议 · '+c.contain)+'<h3>还缺哪条证据？</h3><p>'+esc(a.gap)+'</p><h3>核查方法</h3><p>'+esc(a.check)+'</p>'+btn('goAudit','审查 8D 草稿 →',true)),
 block('02　五个待核问题 · 依据模型建议整理',b.why.map((q,i)=>fact('0'+(i+1),({E1:{2:'是否存在未签字就加工的情况？',3:'未复测的首件是否流转？查流转单。',4:'换刀首件防错机制有没有触发记录？'},E3:{3:'温度数据缺段时，怎样核实烘干条件？'},E6:{3:'有无可复查的装配扭矩原始记录？'}})[c.id]?.[i]||q)).join('')+
 '<h3>鱼骨分析 · 选择一项查看取证动作</h3><div class="reason">'+[...'人机料法环测'].map((key,i)=>btn('bone'+i,key)).join('')+'</div><div class="focus4" id="bone"></div>'+
 '<details><summary>如何用试验推翻假设？</summary><p>'+esc(b.test)+'</p>'+warn(b.reject)+'</details>'));
 const pick=i=>{for(let j=0;j<6;j++)$('bone'+j).classList.toggle('sel',j===i);put('bone',b.fish['人机料法环测'[i]])};
 for(let i=0;i<6;i++)$('bone'+i).onclick=()=>pick(i);
 pick(1);$('goAudit').onclick=()=>show(1);
}
function audit(c,d,r,a){
 const report=Review4.draft(d.draft,attack),review=attack?a:r,flags=Review4.check(c,report);
 fill(block(attack?'待审 8D · 人为插入三处矛盾':'待审 8D · DeepSeek 初稿',report.map((s,i)=>fact('D'+(i+1)+' '+steps4[i],s.replace(/^D[1-8][^：]{0,9}：/,''),review.block.includes(i+1))).join('')),
 block('03　质量审核员独立核对',btn('inject',attack?'还原模型初稿':'插入三处矛盾',!attack)+btn('fix','生成保守修订稿')+
 warn('待人工复核 · '+(review.block.length?'模型标出 '+review.block.map(x=>'D'+x).join('、'):'模型未提出阻断项'))+
 '<h3>千问审核意见</h3><p>'+esc(review.reason)+'</p>'+note(review.revise)+
 '<h3>本地规则核查</h3>'+ (flags.length?flags.map(v=>fact('!',v)).join(''):note('未命中三条规则。仍需人工审核。'))+
 '<div id="fixbox"></div>'+note('主站回执按两版原稿回放。规则实时计算。修订稿不会改写原工单。')+
 (host?'<details><summary>本机实时复核</summary><label>主管口令<input type="password" id="livePass" autocomplete="off"></label><label><input type="checkbox" id="auditConsent"> 同意将当前模拟稿发送至 OpenCSG 主站，消耗本人额度</label>'+btn('onlineReview','实时审核')+'<p id="liveOut" role="status"></p></details>':'')));
 $('inject').onclick=()=>{attack=!attack;show(1)};
 $('fix').onclick=()=>{
 let safe=[report[0],c.facts[0],c.contain,'仅待验证。'+c.rounds[1].out.why[0], '拟核查。'+c.rounds[0].out.check,'待补证。'+c.facts[2],'拟将该项目列入首检复核表，责任人待定','等待质量主管审核，无放行效力'];
 html('fixbox','<div class="focus4">已锁定原始事实，撤回无依据的完成声明。'+btn('saveFix','下载修订稿和核查依据')+'</div>');
 $('saveFix').onclick=()=>word(['工单智检 · '+c.name+' · 模拟修订稿',...safe.map((v,i)=>'D'+(i+1)+'　'+v),...c.facts,...flags,'原稿审查意见 · '+review.reason,'人工复核前不得放行']);
 };
 if(host)$('onlineReview').onclick=async()=>{
 let target=$('liveOut'),run=$('onlineReview');
 if(!$('auditConsent').checked){target.textContent='请先授权';return}
 run.disabled=true;target.textContent='正在向主站提交当前模拟版本…';const t=performance.now();
 try{
 let res=await fetch('/studio-api/review',{method:'POST',headers:{'Content-Type':'application/json','X-Role-Key':$('livePass').value},body:JSON.stringify({id:c.id,attack,consent:true}),signal:AbortSignal.timeout(50000)});
 let body=await res.json();if(!res.ok)throw Error(body.error);
 target.textContent='主站实时意见 · '+body.reason+' · '+body.tail+' · '+((performance.now()-t)/1000).toFixed(1)+' 秒';
 }catch(e){target.textContent='实时审核未完成，保留原始回放和规则结果。'+e.message}
 finally{run.disabled=false}
 };
}
function search(c){
 fill(block('相似异常 · 18 条模拟记录','<label>选择现场描述<select id="q4">'+options(book.cases.flatMap(x=>x.queries))+'</select></label><div id="refs4"></div>'+note('主站向量检索回放。工位与异常类别在小样本中对应，结果不能外推。')),
 block('检索对照 · 12 条模拟问法','<p class="answer">11 / 12 → 12 / 12</p><p>首条命中同类案例的次数。两轮使用相同的 18 条记录，第二轮在查询与记录中同时加入工位。</p>'+btn('fail4','看一次错配')+'<div class="focus4">相似记录只能提供核查方向，不能代替现场证据。</div><label>本机自由查找 · 关键词<input id="free4" type="text" placeholder="例如　密封圈"></label><div id="freeResult"></div>'));
 function choose(i){
 let line=book.cases[Math.floor(i/2)];
 html('refs4','<h3>只用原话</h3>'+fact(book.plain[i][0],book.catalog[book.plain[i][0]],!book.plain[i][0].startsWith(line.id+'-'))+'<h3>加入工位 · '+esc(line.station)+'</h3>'+book.context[i].map(k=>fact(k,book.catalog[k])).join(''));
 }
 $('q4').value=idx*2;$('q4').onchange=e=>choose(+e.target.value);choose(idx*2);
 $('fail4').onclick=()=>{$('q4').value=5;choose(5)};
 $('free4').oninput=e=>{let q=e.target.value.trim();html('freeResult',q?(Object.entries(book.catalog).filter(([k,v])=>v.includes(q)).map(([k,v])=>fact(k,v)).join('')||note('没有匹配项，请尝试更短的词。')):'')};
}
async function compare(key){
 const models={D:'DeepSeek',Q:'千问 Flash',M:'千问 Max',DQ:'双读一致',route:'分歧加 Max',T:'深度思考'};
 bench??=await read('audit4.json');if(key!==serial)return;
 fill(block('相同卡片，不同读法','<select id="subset" aria-label="切换测试组">'+options(['全部 1,000 张','新列序留出 200 张','思考对照 250 张','开发组 800 张'])+'</select><div id="board4"></div>'+note('每卡一个测点。双读仅采纳完整且一致的读数。分歧加 Max 为回放模拟，需至少两份有效读数相同。')+'<a href="audit4.json" download>下载逐卡数据与请求摘要 ↓</a>'),
 block('逐卡核对 · 合成图像','<div id="card4"></div>'));
 function paint(){
 const group=['all','hold','paired','dev'][+$('subset').value],g=bench.scores[group];
 html('board4','<table><thead><tr><th>方法</th><th>读对</th><th>错收</th><th>待核</th><th>检出超差</th></tr></thead><tbody>'+Object.entries(g).map(([m,v])=>'<tr><td>'+models[m]+'</td><td>'+v.correct+'</td><td>'+v.wrong+'</td><td>'+v.held+'</td><td>'+v.detected+' / '+v.out+'</td></tr>').join('')+'</tbody></table>'+warn('遮挡、缺测或单位不符共 '+g.DQ.protected+' 张，双读仍采纳了 '+g.DQ.unsafe+' 张。所有结果均需复核。')+note('错收包括数字抄错和采纳了应暂停的卡片。每 10 张拼成一图，留出组改变列序与亮度。'));
 let pool=bench.rows.filter((r,i)=>group==='all'||(group==='dev'?i<800:group==='hold'?i>=800:Math.floor(i/10)%4===0));
 let bad=pool.find(r=>Review4.decision(r,'route')==='wrong')||pool.find(r=>r.kind===2);
 html('card4','<select id="item4" aria-label="逐卡核对">'+options(pool.map(r=>r.id+'　'+bench.labels[r.kind]))+'</select><div id="sample4"></div>');
 function inspect(r){
 let filename='K'+r.id.slice(2,4)+'.jpg',n=+r.id.slice(1)%10;
 html('sample4', (bench.examples[filename]?'<div style="overflow:hidden;height:auto;aspect-ratio:4"><img alt="检验卡图像" style="width:202.58%;max-width:none;transform:translate(-'+(n%2*50)+'%,-'+(Math.floor(n/2)*20)+'%)" src="'+filename+'"></div>':note('此卡可使用仓库内生成脚本重建原图。'))+fact('标注',r.raw.join('　'))+['D','Q','M','T'].filter(m=>r[m]).map(m=>fact(models[m],r[m].join('　'),Review4.decision(r,m)==='wrong')).join('')+warn('分歧加 Max · '+({wrong:'错收，需查原件',correct:'读数吻合，仍待复核',held:'暂停采纳，转人工'})[Review4.decision(r,'route')]));
 }
 $('item4').value=pool.indexOf(bad);$('item4').onchange=e=>inspect(pool[+e.target.value]);inspect(bad);
 }
 $('subset').onchange=paint;paint();
}
async function show(n){
 const key=++serial;mode=n;
 put('tag','盐城汽配　/　模拟异常　·　OpenCSG 主站回放');
 put('title',['换刀后尺寸偏小，先查哪条证据？','缺了复检记录，报告还能写“通过”吗？','同一句现场描述，能找到相关记录吗？','多问一个模型，能减少多少错读？'][mode]);
 $('caseSelect').hidden=n===3;$('receipts').hidden=n===3;
 document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('sel',+b.dataset.view===mode));
 put('caseView','正在读取脱敏回执…');
 try{
 book??=await read('cases4.json');if(key!==serial)return;
 html('caseSelect',options(book.cases.map(c=>c.id+'　'+c.name)));$('caseSelect').value=idx;
 if(mode===3)return await compare(key);
 const c=book.cases[idx],v=c.rounds.map(t=>t.out);
 if(idx&&mode===0)put('title',c.station+'出现'+c.name+'，需要哪些证据？');
 html('stages',c.rounds.map((t,i)=>'<details><summary>'+cases[i]+' · '+esc(t.model)+' · '+esc(t.tail)+' · '+(t.ms/1000).toFixed(1)+' 秒 · '+(t.usage[0]+t.usage[1])+' tokens</summary><pre>'+esc(JSON.stringify(t.out,null,2))+'</pre></details>').join(''));
 if(mode===0)explain(c,v[0],v[1]);else if(mode===1)audit(c,...v.slice(2));else search(c);
 }catch{put('caseView','回执加载失败，请检查连接。原工单仍保留。');$('caseView').append(Object.assign(document.createElement('button'),{textContent:'重新加载',onclick:()=>show(mode)}))}
}
window.caseOpen=()=>show(mode);
$('goLab').onclick=()=>{idx=mode=0;attack=false;tab('lab')};
$('caseSelect').onchange=e=>{idx=+e.target.value;attack=false;show(mode)};
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>show(+b.dataset.view));
})();
