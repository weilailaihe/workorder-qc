<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>工单智检 · 划伤复核队列</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f4f6;color:#25334a;font:16px/1.7 "Microsoft YaHei",sans-serif}header{background:#a70e23;color:white;padding:23px max(4%,(100% - 1130px)/2)}main{max-width:1130px;width:92%;margin:auto}h1{font-size:clamp(26px,3.2vw,40px);margin:12px 0 0}h2{font-size:21px;margin:0 0 10px}header p{margin:0}section{margin:18px 0;background:white;padding:22px 26px;border-radius:12px}button,select,input{font:inherit;accent-color:#be1627}button,select{border:1px solid #ccd1d8;background:white;color:inherit;padding:6px 13px;border-radius:6px;cursor:pointer}button:hover,button.active{background:#ae182a;color:white}small,footer{color:#55647b;font-size:14px}b,a{color:#ad182e}.flex{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;margin:22px 0}.grid b{display:block;font-size:32px;line-height:1.3}.bar{display:flex;height:33px;background:#e8eaee;overflow:hidden;border-radius:4px;margin:10px 0}.bar div{transition:width .15s}.warn{background:#fff2dd;padding:12px 16px;border-radius:6px;color:#844409}input[type=range]{width:100%;margin:22px 0}table{border-collapse:collapse;width:100%;font-size:15px}th,td{padding:9px 10px;text-align:left;border-bottom:1px solid #edf0f1;white-space:nowrap}th{background:#f4f5f6}footer{margin:24px auto 50px}#queue{overflow:auto;max-height:420px}summary{cursor:pointer}#up{max-width:100%}#why{margin-top:12px}body:not(.live) .liveonly{display:none}@media(max-width:650px){.grid{grid-template-columns:1fr 1fr}section{padding:16px}}
</style><header><div>工单智检　 /　 公开数据回放　·　钢板缺陷</div><h1>优先复核多少条，才能找出更多划伤？</h1><p>1,941 条已知缺陷中有 581 条划伤。分数只影响复核顺序，所有记录都要人工确认。</p></header>
<main><section><div class=flex><h2>优先分流阈值　<b id=val></b></h2><div><button data-set=20>优先找全</button> <button data-set=50>默认阈值</button> <button data-set=80>缩小队列</button></div></div>
<input type=range id=th min=0 max=100 value=50 aria-label="划伤分数阈值"><div class=grid id=metrics></div>
<div class=bar id=bar></div><small id=legend></small><div class=warn id=why></div>
</section><section><h2>跨钢种压力测试</h2><p>只用 A300 训练再识别 A400，划伤召回率为 15.2%。反向测试为 0.6%。下表固定阈值 0.50，避免把混合钢种的验证结果用在陌生产线上。</p><details><summary>查看各折及跨钢种测试</summary><div style="overflow:auto" id=folds></div></details></section>
<section class=liveonly><h2>导入相同格式的检测特征</h2><p>表头须为 23 个 UCI 特征，最多 500 行。已收录样本复用折外分数，未收录的来源进入人工队列。原表不发送至云端。</p><a href=/steel-example.csv>下载 8 条公开示例</a>　<input id=up type=file accept=".csv"><button id=send>本机检查</button><div id=out></div></section>
<section><div class=flex><h2>核查原始行号</h2><select id=filter aria-label="队列筛选"><option>全部</option><option>优先的划伤</option><option>其他缺陷被优先</option><option>划伤未优先</option><option>其他缺陷未优先</option></select></div><small>按分数降序，显示当前筛选的前 50 条。行号从 Faults.NNA 第一行开始。<span class=liveonly>点击建单会生成待复核的本机模拟工单。</span></small><div id=queue></div></section>
<footer>数据来自 <a href="https://doi.org/10.24432/C5J88N">UCI Steel Plates Faults</a>，Buscema、Terzi、Tastle（2010），许可 <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>。本页合并两类划伤标签，去除四列坐标，用其余 23 项特征训练本地随机森林。五折分层交叉验证，每条记录仅使用未见该记录的模型评分。这里展示的是结构化特征分流，与 OpenCSG 图文测试分开计分。无良品，不能推断良品误检率。滑块为事后探索，不能据此承诺产线效果。</footer></main>
<script>
const data=STEEL_DATA, $=k=>document.getElementById(k),pct=n=>(100*n).toFixed(1)+'%',live=location.origin==='http://127.0.0.1:5189',labels=['优先的划伤','其他缺陷被优先','划伤未优先','其他缺陷未优先']
if(live)document.body.classList.add('live')
function table(head,rows){return '<table><thead><tr>'+head.map(v=>'<th>'+v+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>'}
$('folds').innerHTML=table(['测试','样本','精确率','召回率','F1'],Object.entries(data).filter(([k])=>k!='rows').map(([k,r])=>[k.replace('fold','第 ').replace('pooled','五折合并').replace('to',' → '),r.n,pct(r.precision),pct(r.recall),r.f1]))
let make=id=>live?'<button data-id="'+id+'">转待复核工单</button>':''
function update(){
const t=$('th').value/100;$('val').textContent=t.toFixed(2);document.querySelectorAll('[data-set]').forEach(b=>b.className=b.dataset.set==$('th').value?'active':'')
let counts=[0,0,0,0],rows=data.rows.map(([i,f,y,p])=>{let k=(p>=t?0:2)+(y?0:1);counts[k]++;return [i,f,y,p,k]}).sort((a,b)=>b[3]-a[3])
let [tp,fp,fn,tn]=counts,n=tp+fp
$('metrics').innerHTML=[['优先复核',n+' 条'],['找出的划伤',tp+' 条'],['精确率',n?pct(tp/n):'—'],['划伤召回率',pct(tp/581)]].map(([a,b])=>'<div>'+a+'<b>'+b+'</b></div>').join('')
$('bar').innerHTML=counts.map((v,i)=>'<div style="width:'+(100*v/1941)+'%;background:'+['#097667','#db9235','#bc1425','#d5dae2'][i]+'"></div>').join('')
$('legend').textContent=counts.map((v,i)=>['绿','橙','红','灰'][i]+' · '+labels[i]+' '+v).join('　')
let delta=(x,u)=>x==0?'相同':(x>0?'增加':'减少')+Math.abs(x)+u
$('why').textContent='与默认阈值相比，优先复核量'+delta(n-544,' 条')+'，找出的划伤数'+delta(tp-520,' 条')+'。仍有 '+fn+' 条划伤留在普通队列。'
$('queue').innerHTML=table(['原始行','折号','真实标签','划伤分数','结果',live?'操作':''],rows.filter(r=>!$('filter').selectedIndex||r[4]==$('filter').selectedIndex-1).slice(0,50).map(([i,f,y,p,k])=>[i,f,y?'划伤':'其他缺陷',p.toFixed(4),labels[k],make(i)]))
}
$('filter').onchange=$('th').oninput=update;document.querySelectorAll('[data-set]').forEach(b=>b.onclick=()=>{$('th').value=b.dataset.set;update()});update()
async function api(path,body){let r=await fetch(path,{method:'POST',headers:{'X-QC':'1'},body});if(!r.ok)throw Error();return r.json()}
document.addEventListener('click',async e=>{let i=e.target.dataset.id;if(!i||!live)return;e.target.disabled=true;try{let b=new FormData();b.set('threshold',$('th').value);let d=await api('/steel/order/'+i,b);location.href='/#'+d.id}catch{e.target.disabled=false;alert('工单未创建，请检查本机服务')}})
$('send').onclick=async()=>{let f=$('up').files[0];if(!f)return;let body=new FormData();body.set('file',f);try{let r=await api('/steel/check',body);$('out').innerHTML=table(['行','来源','折外分数','处理'],r.map(x=>[x.row,x.source?'UCI '+x.source:'待验证',x.source?x.score.toFixed(4):'—',x.source?make(x.source):'仅人工复核']))}catch{$('out').textContent='请核对 UTF-8 编码、模板表头和数据格式。'}}
</script></html>
