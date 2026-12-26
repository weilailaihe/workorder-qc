<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>工单智检 · 跨工位验证</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#1b2c3b;font:16px/1.65 "Microsoft YaHei",sans-serif;border-top:5px solid #b31129}header,main{max-width:1170px;margin:auto;padding:17px 26px}header,.line,nav,.cards{display:flex;gap:18px;justify-content:space-between;align-items:center;flex-wrap:wrap}header{border-bottom:1px solid #d1dae0}a,b,strong{color:#af1427;text-decoration:none}header b{font-size:21px}h1{margin:0;font-size:32px}h2{font-size:21px;margin:5px 0}p,small{color:#506073}section,article{background:white;border:1px solid #e1e6eb;margin:19px 0;padding:22px;border-radius:9px}.cards{margin:17px 0}.cards div{flex:1;min-width:145px}strong{display:block;font-size:30px;font-variant-numeric:tabular-nums}select,button{border:1px solid #d3dbe1;background:white;font:inherit;cursor:pointer;padding:6px 11px;border-radius:5px}button{color:white;background:#aa142a}table{width:100%;text-align:left;font-size:15px;border-collapse:collapse}td,th{border-bottom:1px solid #e4e9ee;padding:11px;white-space:nowrap}th{background:#f5f7f9}td small{display:block}.sc{overflow:auto}.bar{display:block;width:125px;height:7px;margin-top:6px;background:#e1e6e9}.bar i{display:block;background:#098577;height:100%}.warn{background:#fff1ef;color:#9f1327;border-left:3px solid #b31129;padding:11px 16px}.hot{color:#b31129}summary{cursor:pointer}p{margin:12px 0}.foot{font-size:14px;color:#627388}#case{padding:14px 0}label{font-size:15px}tr:hover{background:#f7f8fb}nav a{font-size:15px}
</style><header><b>工单智检　/　跨工位验证</b><nav id=nav><a href="/replay">案例回放</a><a href="/">工单</a><a href="/audit">主站回执</a></nav></header>
<main><h1>换一台机床，先复核哪些记录？</h1>
<p>三台博世数控铣床轮流留出。用另两台机床的五道工序训练，本机只参与评估或单列的正常样本校准。下方可切换到十道未参加训练的工序。</p>
<section><div class=line><h2>01　振动异常排查</h2><select id=set aria-label="测试范围"><option value=0>五道同类工序 · 684 条</option><option value=1>十道新增工序 · 1,018 条</option></select><select id=mode aria-label="校准方式"><option value=0>直接迁移</option><option value=1>每组先采十条正常参考</option></select></div>
<div id=stats class=cards></div><div class=sc><table><thead><tr><th>留出机床</th><th>总数</th><th>优先复核</th><th id=method>振幅基线</th><th id=test>本地模型</th><th>队列内正常</th><th>队列外异常</th></tr></thead><tbody id=machines></tbody></table></div>
<p id=explain></p><p class=warn id=tip></p>
<div class=line><label>回查队列外异常　<select id=missing></select></label><button id=create>转为模拟工单</button></div><div id=case></div>
<details><summary>查看全部记录和优先顺序</summary><p>排名限同一机床、同一道工序。分数用于排序，未经概率校准。</p><div class=sc style="max-height:420px"><table><thead><tr><th>样本代号</th><th>机床</th><th>工序</th><th>模型得分</th><th>组内排名</th><th>优先</th><th>原标签</th></tr></thead><tbody id=details></tbody></table></div></details></section>
<section><div class=line><h2>02　钢板图像换来源，旧阈值还能用吗？</h2><select id=metric aria-label="图像复核策略"><option value=threshold>沿用各方案的校准阈值</option><option value=queue>每套图先查前 20%</option></select></div>
<p>三套数据共 2,449 张留出图。前一列只用另外两套训练和校准，后一列只用本来源的训练组和校准组，两列都在同一批留出图上测试。</p>
<div class=sc><table><thead><tr><th>测试来源</th><th>留出图</th><th>划伤图</th><th>跨来源模型</th><th>本来源重训</th><th>跨来源漏例</th></tr></thead><tbody id=steel></tbody></table></div>
<p class=warn id=caution></p><p>有些工位并不适合复制旧模型。换相机、光源或材料前，先收集带标签的本地样本，按独立批次核验。全部钢板图都有某类缺陷，误报仅指把其他缺陷当作划伤。</p></section>
<section><h2>03　赛区凭证与本地验证分开核对</h2><p>上方是本地树模型回放。图文初筛和 8D 问答走 OpenCSG 主站。合成用例 T01 与 V02 均返回预期标签，共 492 tokens。盐城站项目主账号绑定和接口认定尚未核实。</p><small>数据来源　Bosch Research CNC Machining（CC BY 4.0，已提取时域和频域特征） · CR7-DET · NEU-CLS · X-SDD。只用于复核排序。公开记录不能证明现场收益。</small></section></main>
<script>
const [rows,steel]=DATA_JSON,$=x=>document.getElementById(x),offline=location.protocol==='file:',sum=(a,key)=>a.filter(x=>x[key]).length;
if(offline){$('nav').hidden=true;$('nav').style.display='none';$('create').hidden=true}
function tr(id,items){let line=$(id).insertRow();for(const t of items)line.insertCell().innerHTML=t}
function bar(n,t){return t?n+' / '+t+'<span class=bar><i style="width:'+100*n/t+'%"></i></span>':'无异常样本'}
function selectCase(){let x=rows.find(r=>r.key===$('missing').value),cal=+$('mode').value;
$('case').textContent=x?x.m+'　'+x.op+'　样本 '+x.key+'，本组第 '+(cal?x.relRank:x.aiRank)+' 位。标签为振动异常，仍需核对设备和质量记录。':'当前分组无漏例。';$('create').disabled=!x}
function draw(){
let extra=+$('set').value,cal=+$('mode').value,a=rows.filter(x=>x.part===extra&&(!cal||!x.ref)),base=cal?'fixedTop':'baseTop',test=cal?'relTop':'aiTop',q=sum(a,test),y=sum(a,'y'),tp=sum(a.filter(x=>x.y),test)
$('method').textContent=cal?'原模型':'振幅基线';$('test').textContent=cal?'校准模型':'本地模型'
$('stats').innerHTML=[['参与对照',a.length],['优先复核',q],['优先发现异常',tp+' / '+y],['队列外异常',y-tp]].map(([t,n])=>'<div>'+t+'<strong>'+n+'</strong></div>').join('')
$('machines').replaceChildren();for(let m of ['M01','M02','M03']){let b=a.filter(x=>x.m===m),p=b.filter(x=>x.y),v=sum(p,test);tr('machines',[m,b.length,sum(b,test),bar(sum(p,base),p.length),bar(v,p.length),sum(b,test)-v,p.length-v])}
$('explain').textContent='按机床和工序分别取前 20%，向上取整。'+(cal?'剔除 '+(extra?290:150)+' 条正常参考后重算两个队列，不能与全量结果直接比较。':'目标机床未参与训练。两种方法复核条数相同。')+(extra?' M03 缺 OP14，其他新增工序均无异常标签，无法估计该机召回率。':'')
$('tip').textContent='若把剩余记录直接放行，会遗漏 '+(y-tp)+' 条已知振动异常。系统只调整复核顺序，不自动判定成品不合格。'
$('missing').replaceChildren();$('details').replaceChildren()
for(let r of a.sort((a,b)=>a.key.localeCompare(b.key))){if(r.y&&!r[test])$('missing').add(new Option(r.m+'　'+r.op+'　'+r.key,r.key));tr('details',[r.key,r.m,r.op,(cal?r.rel:r.ai).toFixed(4),cal?r.relRank:r.aiRank,r[test]?'是':'否',r.y?'振动异常':'正常'])}
selectCase()}
function visual(){let q=$('metric').value==='queue';$('steel').replaceChildren()
for(let [k,s] of Object.entries(steel)){
let fields=['other','site'].map(m=>{let x=s[m],a=[...s.rows].sort((a,b)=>b[m]-a[m]),b=q?a.slice(0,x.queue):a.filter(r=>r[m]>=x.t),tp=sum(b,'y');return [bar(tp,s.positives)+'<small>'+(q?'查 '+b.length+' 张':'阈值 '+x.t)+' · 误报 '+(b.length-tp)+'</small>',a.find(r=>r.y&&!b.includes(r))?.file||'无']})
tr('steel',[k,s.n,s.positives,fields[0][0],fields[1][0],fields[0][1]])}
$('caution').textContent=q?'NEU 先查 214 张，跨来源排序找到 26 张划伤，仍有 154 张划伤排在队列之外。':'NEU 沿用外部阈值 0.65 时没有一张图被提示，180 张划伤全部漏掉。切换到等量复核，检验排序本身是否可靠。'}
$('create').onclick=async()=>{let b=$('create');b.disabled=true;try{let r=await fetch('/transfer/order/'+$('missing').value+'?cal='+$('mode').value,{method:'POST',headers:{'X-QC':'1'}});if(!r.ok)throw Error();location.href='/#'+(await r.json()).id}catch{$('case').textContent='建单失败，请检查本机服务。';b.disabled=false}}
$('set').onchange=$('mode').onchange=draw;$('metric').onchange=visual;$('missing').onchange=selectCase;draw();visual()
</script></html>
