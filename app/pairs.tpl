<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>背光钣金 · 工单智检</title>
<style>
*{box-sizing:border-box}body{font:16px/1.65 "Microsoft YaHei",sans-serif;color:#212934;background:#f4f5f6;border-top:5px solid #b21725;margin:0}main{max-width:1160px;margin:auto;padding:22px}nav,.line,header{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px}b,a,strong{color:#a41929}h1{font-size:clamp(24px,3vw,34px);margin:18px 0 5px}p,h2{margin:4px 0 12px}h2{font-size:22px}section,details{background:white;padding:20px;border:1px solid #ddd;margin:15px 0}button,input,select{padding:8px 12px;border:1px solid #cbd0d6;color:inherit;font:inherit;background:white;cursor:pointer;border-radius:6px;max-width:100%}button:hover{border-color:#b21725}.red{background:#b21725;color:white}button:disabled{opacity:.5}small,footer{font-size:14px;color:#57616c}article{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(270px,1fr);gap:24px}.strip{display:grid;grid-template-columns:repeat(3,1fr);gap:15px}.strip div{border-left:3px solid #bd1b29;padding-left:15px}strong{display:block;font-size:28px}canvas,img{display:block;width:100%;background:#111}#cloud{background:#f2f4f6;padding:13px;white-space:pre-line;font-size:15px;margin:15px 0}#zoom{margin-top:10px}summary{cursor:pointer;font-weight:bold}#msg,#err{color:#b21725;display:block}form>*{margin:7px 0}label{display:block}table{width:100%;text-align:left;border-collapse:collapse;margin-bottom:10px}td,th{padding:9px;border-bottom:1px solid #ddd}#side{max-width:400px}#navs a{margin-left:15px}[hidden]{display:none!important}@media(max-width:740px){article,.strip{grid-template-columns:1fr}main,section,details{padding:12px}table{font-size:14px}td,th{padding:4px}}
</style><main><header><b>工单智检　/　背光钣金件</b><span id=navs><a href="/trial#lot">批量建单与计时</a><a href="/factory">钢板划伤</a><a href="/">返回工作台</a></span></header>
<h1>先检查机位，再核对透光线</h1><p>公开采集的两路相机图像按时间配对。下面回放后段 94 组。原方案同时使用两张图，改进方案只分析相机 724 的局部亮线。</p>
<section class=strip><div>原双视角分类器<strong>21 漏判 · 24 误报</strong>跨时段测试表现下降</div><div>局部透光规则<strong>0 漏判 · 1 误报</strong>同一测试集上复盘后的结果</div><div>图像向下移 30 像素<strong>94 组要求重拍</strong>模拟扰动，机位检查拦截</div></section>
<nav><select id=filter aria-label=样本组><option value=all>全部 94 组</option><option value=miss>原模型漏判</option><option value=fp>改进后误报</option><option value=good>正常件</option><option value=cloud>主站 · 原图局部</option><option value=ref>主站 · 参照图</option><option value=diff>主站与标注不符</option></select>
<select id=sim aria-label=相机情况><option value=raw>原始机位</option><option value=shift>模拟下移 30 像素</option><option value=flipped>模拟镜像</option></select>
<div><button id=prev>上一组</button>　<span id=pos></span>　<button id=next>下一组</button></div></nav>
<section><article><div>
<div class=line><b id=case></b><small id=stamp></small></div>
<canvas id=pic width=700 height=250 aria-label="相机724等比例缩略图"></canvas><small id=explain></small><canvas id=zoom width=900 height=228 aria-label="加强筋局部放大图"></canvas><small>固定局部放大 · 用于原图对照</small><div id=ref hidden><img id=contrast alt="三行亮度差图像"><small>上为正常参照，中为裂纹参照，下为待检区域。主站收到的参照图如上。</small></div>
<details><summary>查看同一秒的相机 723 图像</summary><img id=side alt="对侧视角"></details>
</div><div><h2 id=decision></h2><p id=score></p><p id=old></p><p id=truth></p><div id=cloud></div><p id=raw></p><button class=red id=make>重算并创建待复核工单</button><small id=hint></small><div id=msg role=status></div></div></article></section>
<details id=upload><summary>试用自己的同机位图片</summary><form id=form><p>仅适用相机 724 的同尺寸、同工装背光原图。定位孔通过也不能证明相机一致。仅作复核试验，无法出具放行意见。</p>
<input name=batch required maxlength=32 placeholder="脱敏批号，例如 LOT-25"><input required name=file type=file accept="image/png,image/jpeg"><small>700 × 250 或 2800 × 1000，PNG / JPEG，限 5 MB。</small>
<label><input type=checkbox name=fixture required> 已确认同工装、同机位，图片可以在本机保存。</label>
<label><input type=checkbox name=online id=use disabled> 本次允许将局部亮度差和两张公开参照图发送至 <b id=gateway>当前模型网关</b>，可能消耗额度。</label>
<button class=red>校验机位并建单</button><span id=err role=status></span></form></details>
<details open><summary>比较两种算法，也检查失效条件</summary><table><thead><tr><th>检查方式</th><th>检出裂纹 / 61</th><th>误报正常件 / 33</th></tr></thead><tbody>
<tr><td>原双视角模型</td><td>40</td><td>24</td></tr><tr><td>局部透光规则</td><td>61</td><td>1</td></tr><tr><td>下移，跳过机位检查</td><td>57</td><td>33</td></tr><tr><td>镜像，跳过机位检查</td><td>40</td><td>26</td></tr></tbody></table>
<p>原图、镜像和下移均来自同一批图像。后两组经过机位检查后全部退回重拍，不计为正确分类。透光规则来自对原模型错误的分析。另按各类采集先后分五段，轮流留一段测试，在 312 组上合计漏判 1 组、误报 1 组。分段只重新估计阈值，不能替代新批次验证。</p><p id=summary></p>
<small>正常件与裂纹件的拍摄时段不重叠，可能有采集偏差。按相同时间戳配对，缺少独立序列号。框线是算法的观察区域，数据源没有像素级裂纹标注。上传入口只做人工辅助。</small></details>
<footer>Pasanisi, Davide 与 Consorzio Intellimech（2026） · <a href="https://doi.org/10.5281/zenodo.18731788">Zenodo 18731788</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · 已缩小、裁切并叠加检测标记</footer></main>
<script>
const d=DATA_HERE
const $=id=>document.getElementById(id),online=location.origin==='http://127.0.0.1:5189',limit=d.results.local.t,api=d.rows.filter(x=>x.api)
let rows=d.rows,k=rows.findIndex(x=>x.id==='P269'),serial=0
$('navs').hidden=$('make').hidden=$('upload').hidden=!online
$('form').elements.batch.pattern='[0-9A-Za-z_\\x2D]+'
if(online)fetch('/api').then(r=>r.json()).then(a=>{$('use').disabled=!a.ready;$('gateway').textContent=a.gateway})
$('summary').textContent=['M','C'].map((prefix,i)=>{let s=api.filter(x=>x.api.case.startsWith(prefix));return ['主站原图局部','主站参照图'][i]+'在 '+s.filter(x=>x.y).length+' 组裂纹中提示 '+s.filter(x=>x.y&&x.api.pred).length+' 组，在 '+s.filter(x=>!x.y).length+' 组正常件中误报 '+s.filter(x=>!x.y&&x.api.pred).length+' 组。'}).join('')+'前两组样本不同。对参照图组再跑原始局部，16 组裂纹中提示 '+d.rows.filter(x=>x.raw&&x.raw.pred&&x.y).length+' 组，正常件误报 '+d.rows.filter(x=>x.raw&&x.raw.pred&&!x.y).length+' 组。模型不能否决本地报警。'
function draw(){
 let x=rows[k],a=x.api,sim=$('sim').value,bad=sim!=='raw',v=++serial
 $('prev').disabled=!k;$('next').disabled=k===rows.length-1;$('make').disabled=bad
 $('pos').textContent=(k+1)+' / '+rows.length;$('case').textContent=x.id+'　/　GX433724';$('stamp').textContent=x.stamp.replace('--',' ').slice(0,19)
 $('ref').hidden=bad||!x.contrast;if(x.contrast)$('contrast').src=x.contrast
 $('side').src=x.side;$('msg').textContent=''
 let img=new Image();img.onload=()=>{if(serial!==v)return;let c=$('pic').getContext('2d');c.fillStyle='black';c.fillRect(0,0,700,250);c.save();if(sim==='flipped'){c.translate(700,0);c.scale(-1,1)}c.drawImage(img,0,sim==='shift'?30:0);c.restore();$('zoom').getContext('2d').drawImage($('pic'),350,84,300,76,0,0,900,228)
 c.strokeStyle='#39E7D4';c.lineWidth=2;c.strokeRect(460,178,96,69)
 if(!bad){c.strokeStyle='#ffd064';c.strokeRect(375,105,255,35);c.strokeStyle='#FF4355';c.lineWidth=3;c.strokeRect(x.cx-14,x.cy-6,28,12)}}
 img.src=x.pic;$('explain').textContent=bad?'青框定位孔偏离，必须重拍。':'青框为定位孔，黄框为检测区域，红框为最强透光位置。'
 $('decision').textContent=bad?'机位异常 · 请重拍':x.light>=limit?'重点核查透光线':'常规人工复核'
 $('score').textContent=bad?'已停止判读。下方为模拟画面，未调用模型。':'局部分数 '+x.light.toFixed(5)+'　/　阈值 '+limit
 $('old').textContent=bad?'':'原模型分数 '+x.both.toFixed(3)+'，'+(x.both>=.57?'提示裂纹':'未提示裂纹')
 $('truth').textContent='数据集标注为'+(x.y?'裂纹件':'正常件')+(bad?'':(x.light>=limit)==!!x.y?' · 局部规则与标注一致':' · 误报，需保留复核')
 $('cloud').textContent=bad?'需重新采集原图，不能用错位画面建单。':a?[a.case+' 主站回放 · '+a.label,a.evidence,a.model+' · '+a.usage.total_tokens+' tokens','请求尾号 '+a.request_id].join('\n'):'此图没有主站调用记录。可选择“主站 · 参照图”查看模型依据。'
 $('raw').textContent=!bad&&x.raw?x.raw.case+' 同图原始局部 · '+x.raw.label+' · '+x.raw.evidence:''
 $('hint').textContent=online?'　演示工单只使用本机图片和已有记录。':'启动工作台后可在 /pairs 重算并建单。'
}
$('filter').onchange=()=>{rows=d.rows.filter(x=>({all:true,miss:x.y&&x.both<.57,fp:!x.y&&x.light>=limit,good:!x.y,cloud:x.api?.case.startsWith('M'),ref:x.api?.case.startsWith('C'),diff:x.api&&x.api.pred!==x.y})[$('filter').value]);k=0;draw()}
$('sim').onchange=draw;$('prev').onclick=()=>{k--;draw()};$('next').onclick=()=>{k++;draw()}
async function order(fd,button,msg){button.disabled=true;msg.textContent='正在核对图像…'
try{let r=await fetch('/pairs/order',{method:'POST',headers:{'X-QC':'1'},body:fd});if(!r.ok)throw Error(r.status===422?(await r.json()).error:'请检查批号、图片大小、分辨率或本机服务。');let item=await r.json();location.href='/#'+item.id}catch(e){msg.textContent=e.message;button.disabled=false}}
$('make').onclick=()=>{if($('sim').value!=='raw')return;let fd=new FormData();fd.set('id',rows[k].id);order(fd,$('make'),$('msg'))}
$('form').onsubmit=e=>{e.preventDefault();if(e.target.elements.file.files[0].size>5000000){$('err').textContent='文件超过 5 MB';return}order(new FormData(e.target),e.target.querySelector('button'),$('err'))}
draw()
</script></html>
