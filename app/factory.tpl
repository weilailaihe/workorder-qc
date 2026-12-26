<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>工单智检 · 冷轧钢板实拍复核</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f5f4;color:#202632;font:16px/1.65 "Microsoft YaHei",sans-serif;border-top:6px solid #bd1828}main{max-width:1100px;margin:auto;padding:25px 20px}header,nav,.line{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}a,b,small{color:#ac1423}h1{font-size:clamp(24px,4vw,36px);margin:20px 0 0}h2,p{margin:6px 0 14px}section,aside{background:white;padding:22px;margin:16px 0;border:1px solid #ddd}aside{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}strong{display:block;font-size:30px;color:#ad1928}article{display:grid;grid-template-columns:minmax(0,400px) 1fr;gap:32px}img{width:100%;display:block}button,select,input{font:inherit;border:1px solid #ccc;background:white;padding:7px 11px;color:inherit;border-radius:5px}button,select{cursor:pointer}button:hover{border-color:#ad1928}button:disabled{opacity:.5;cursor:default}#make{background:#ae1426;color:white;border:none;padding:11px 20px}small,footer{font-size:14px;color:#616775}#cloud{white-space:pre-line;background:#f6f6f6;padding:14px;font-size:15px;margin:14px 0}progress{width:100%;accent-color:#b91c2c}details{margin:16px 0}summary{cursor:pointer}label{display:flex;gap:6px;align-items:center}input{width:96px}#msg{color:#b91c2c}@media(max-width:740px){article{grid-template-columns:1fr;gap:12px}aside{grid-template-columns:1fr 1fr}section{padding:12px}}
</style>
<main><header><b>工单智检　/　钢板表面检验</b><span id=back><a href="/trial">外部验证</a>　<a href="/pairs">双视角对照</a>　<a href="/">返回工作台</a></span></header>
<h1>哪些钢板需要优先核对划伤？</h1>
<p>中国钢厂冷轧钢板公开图像 · 全部来自缺陷样本。分数只决定复核顺序，低分也不能放行。</p>
<aside><div>留出测试<strong>565 张</strong>其中 98 张标有划伤</div><div>优先队列<strong>84 张</strong>82 张命中，2 张误报</div><div>划伤召回率<strong>83.7%</strong>旧规则为 33.7%</div><div>常规队列<strong>481 张</strong>其中仍有 16 张划伤</div></aside>
<details open><summary><b>加查 17 张边界图，多覆盖 10 张划伤</b></summary>按验证集另选下限 0.43。先看高分 84 张，再查 17 张边界图，合计覆盖 92/98 张划伤，误报 9 张。剩余 464 张还有 6 张划伤，不能跳过。边界图中主站仅提示 1/10 张划伤，模型意见不能取消复核。</details>
<nav><select id=filter aria-label=筛选><option value=all>全部测试图</option><option value=band>人工加查 · 17 张</option><option value=low>加查后仍漏判 · 6 张</option><option value=miss>首轮漏判</option><option value=fp>误报</option><option value=hit>命中</option><option value=api>主站模型对照 · 24 张</option><option value=err>主站与标注不符</option></select><label>跳至 F<input type=number min=1 max=565 id=jump><button id=go>查看</button></label><div><button id=prev>上一张</button>　<span id=pos></span>　<button id=next>下一张</button></div></nav>
<section><article><div><img id=pic alt=冷轧钢板原图><small>原图 400 × 400　/　CR7-DET　/　CC BY 4.0</small></div><div>
<div class=line><b id=num></b><span id=prior></span></div><h2 id=truth></h2><div id=score></div><progress id=bar max=1></progress><p id=base></p><div id=cloud></div>
<button id=make>本机重算并创建待复核工单</button><small id=hint></small><div id=msg role=status></div></div></article></section>
<details open><summary>同一组 24 张图，主站模型和本地模型各看到了什么？</summary><p>固定抽取 12 张含划伤、12 张其他缺陷的图片。OpenCSG 主站识别出 8 张划伤，本地模型识别出 10 张，两者各误报 1 张。按任一提示即优先的方式回放，覆盖 11 张，仍漏掉 R01。这组结果不能外推。另在 17 张边界图中复用 2 条并补测 15 条，模型共提示 4 张，只有 1 张确有划伤。页面仅回放历史结果，不产生 API 费用。</p></details>
<details><summary>数据划分、局限与授权</summary><p>原始 4,140 张，去除重复及跨组近似图片后按编号分为训练 2,468 张、验证 578 张、测试 565 张。阈值 0.74 取自验证集。以标注类别 5 是否存在为准，评估图像级分流。没有合格品、工厂批次或盐城现场记录，无法推算产线漏放率。主站实测不代替盐城站调用证明。</p></details>
<footer>Jiang, Shengquan &amp; Wang, Xiaoyu (2024) · <a href="https://doi.org/10.5281/zenodo.14264153">CR7-DET</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · 原图附本项目分流分数与复核结果</footer></main>
<script>
const data=DATA_HERE
const $=i=>document.getElementById(i),online=location.origin==='http://127.0.0.1:5189',high=x=>x.score>=data.threshold
let list=data.rows,k=159
$('back').hidden=$('make').hidden=!online
$('hint').textContent=online?'　仅创建演示工单，不上传照片。':'启动工作台后访问 /factory 可重算并转入工单。'
function draw(){
 const x=list[k],a=x.api
 $('num').textContent='F'+String(x.id+1).padStart(3,'0')+'　/　'+x.name
 $('pos').textContent=(k+1)+' / '+list.length
 $('pic').src=x.image
 $('prior').textContent=high(x)?'优先复核':x.score>=.43?'人工加查':'常规复核'
 $('truth').textContent='首轮对照 · 标注'+(x.y?'含线状划伤':'为其他缺陷')+' · '+(high(x)?x.y?'命中':'误报':x.y?'漏判':'未误报')
 $('score').textContent='本地划伤分数 '+x.score.toFixed(4)+'　/　优先阈值 0.74'
 $('bar').value=x.score
 $('base').textContent='旧暗纹规则'+(x.old?'检出细长暗纹':'未检出细长暗纹')
 $('cloud').textContent=a?[a.case+'　OpenCSG 主站 · '+a.label,a.evidence,a.model+'　'+a.usage.total_tokens+' tokens',a.time+'　请求尾号 '+a.request_id].join('\n'):'该图未调用主站。切换到“主站模型对照”可查看实际调用。'
 $('prev').disabled=k===0;$('next').disabled=k===list.length-1;$('jump').value=x.id+1;$('msg').textContent=''
}
$('filter').onchange=()=>{list=data.rows.filter(x=>({all:true,miss:x.y&&!high(x),fp:!x.y&&high(x),hit:x.y&&high(x),band:x.score>=.43&&!high(x),low:x.y&&x.score<.43,api:x.api?.case.startsWith('R'),err:x.api&&x.api.pred!==x.y})[$('filter').value]);k=0;draw()}
$('prev').onclick=()=>{k--;draw()};$('next').onclick=()=>{k++;draw()}
$('go').onclick=()=>{let v=Number($('jump').value);if(!Number.isInteger(v)||v<1||v>565)return $('msg').textContent='请输入 1 到 565';$('filter').value='all';list=data.rows;k=v-1;draw()}
$('make').onclick=async()=>{if(!online)return;let id=list[k].id;$('make').disabled=true;$('msg').textContent='正在重新计算 F'+(id+1)
try{let r=await fetch('/factory/order/'+id,{method:'POST',headers:{'X-QC':'1'}});if(!r.ok)throw Error();let d=await r.json();location.href='/#'+d.id}catch{$('msg').textContent='重算或保存失败，请确认依赖、原图与冻结结果一致。';$('make').disabled=false}}
draw()
</script></html>
