<!doctype html><html lang="zh-CN"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>工单智检 · 主站调用核对表</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f6f8;color:#182638;font:16px/1.65 "Microsoft YaHei",sans-serif;border-top:5px solid #b5102c}header,main{max-width:1180px;padding:20px 26px;margin:auto}header,section,.line{display:flex;justify-content:space-between;gap:16px;align-items:center;flex-wrap:wrap}header{border-bottom:1px solid #d7dee5}b,strong,.bad{color:#b5102c}b{font-size:22px}h1{margin:0;font-size:32px}h2{font-size:21px}p,small{color:#506073}article,details,section{background:white;border:1px solid #dee4eb;padding:20px;margin:18px 0}section div{flex:1;min-width:160px}strong{display:block;font-size:29px;font-variant-numeric:tabular-nums}summary{font-weight:bold;cursor:pointer}table{border-collapse:collapse;width:100%;font-size:14px;text-align:left}td,th{padding:11px;border-bottom:1px solid #e3e7ee;white-space:nowrap}th{background:#f6f8fa}td.desc{white-space:normal;min-width:210px}tr:hover{background:#f8f9fa}.bad{background:#fff3f4}select,input{padding:9px;font:inherit;border:1px solid #bbc4cb;border-radius:4px;max-width:100%}input[type=number]{width:92px}.scroll{overflow:auto}label{display:inline-block}#sample{font-weight:bold}small{font-size:14px}
</style>
<header><b>工单智检</b><a id=transfer href="/transfer">跨工位验证</a><span>盐城站　 /　 测试证据　 /　 OpenCSG 主站</span></header><main>
<h1>从测试结论查到每次调用</h1>
<p>模型 deepseek-v4.1-flash-1017。仅统计选定的成功记录，排除探索和失败调用。项目绑定和盐城社区认定待核验。</p>
<section><div>主站回执<strong id=count></strong></div><div>合计 tokens<strong id=tokens></strong></div><div>选定记录总费用估算<strong id=cost></strong></div><div>千单两轮 8D 估算<strong id=unit></strong></div></section>
<div class=line><small>单价按元 / 百万 tokens。默认忙时无缓存，可修改复算。</small><label>输入 <input type=number min=0 step=.1 value=2.2 id=pin></label><label>输出 <input type=number min=0 step=.1 value=8.8 id=pout></label></div>
<p>千单按 YC-045 同等用量推算，仅含两轮文字问答，未计图像、部署、人工和重试。账单以平台实际结算为准。</p>
<details open><summary>汽车部件分派　 /　 关键词命中 17 条，模型命中 29 条</summary><p>按 NHTSA 公开召回标签核对。模型错分的记录置顶，可用请求尾号查找对应批次。</p><label><input id=only type=checkbox checked> 仅显示模型错分</label>
<div class=scroll><table><thead><tr><th>召回编号</th><th>官方分类</th><th>关键词</th><th>模型分派</th><th>请求尾号</th></tr></thead><tbody id=cases></tbody></table></div></details>
<article><div class=line><h2>主站回执明细</h2><select aria-label="按任务筛选" id=filter><option value="">全部任务</option></select><input id=q placeholder="输入 P269、YC-045 或请求尾号"></div>
<p id=sample></p><div class=scroll><table><thead><tr><th>任务 / 案例</th><th>时间 / 请求尾号</th><th>输入 / 输出</th><th>耗时 ms</th><th>摘要或批次编号</th></tr></thead><tbody id=rows></tbody></table></div></article></main>
<script>
if(location.protocol==='file:')document.getElementById('transfer').hidden=true
const [all,car]=DATA_JSON,$=x=>document.getElementById(x)
function table(id,rows){let body=$(id);body.replaceChildren();for(let a of rows){let tr=body.insertRow();if(id==='cases'&&a[1]!==a[3])tr.className='bad';for(let text of a)tr.insertCell().textContent=text;if(id==='rows')tr.lastChild.className='desc'}}
const total=a=>a.reduce((s,r)=>s+r[4]+r[5],0),money=a=>a.reduce((s,r)=>s+r[4]*Math.max(0,+$('pin').value)+r[5]*Math.max(0,+$('pout').value),0)/1e6
for(let g of new Set(all.map(r=>r[0])))$('filter').add(new Option(g,g))
function paint(){
let a=all.filter(r=>(!$('filter').value||r[0]===$('filter').value)&&r.join(' ').toLowerCase().includes($('q').value.toLowerCase().trim()))
$('count').textContent=all.length;$('tokens').textContent=total(all).toLocaleString();$('cost').textContent='¥ '+money(all).toFixed(4);$('unit').textContent='¥ '+(1000*money(all.filter(r=>r[0]==='8D 追问'))).toFixed(2)
$('sample').textContent='当前筛选　'+a.length+' 条　 /　 '+total(a)+' tokens　 /　 约 '+money(a).toFixed(6)+' 元'
table('rows',a.map(r=>[r[0]+' · '+r[1],r[2].slice(5)+' / '+r[3],r[4]+' / '+r[5],r[6]??'—',r[7]]));table('cases',car.filter(r=>!$('only').checked||r[1]!==r[3]).sort((a,b)=>Number(a[1]===a[3])-Number(b[1]===b[3])))}
for(let id of ['q','filter','pin','pout','only'])$(id).oninput=paint;paint()
</script></html>
