<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>工单智检 · 工位验证与计时</title>
<style>
*{box-sizing:border-box}body{margin:0;border-top:5px solid #b21725;background:#f6f6f5;color:#252930;font:16px/1.65 "Microsoft YaHei",sans-serif}main{max-width:1120px;margin:auto;padding:25px 20px}header,.row,nav{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}nav{justify-content:flex-start;gap:22px}a,b,strong{color:#ad1827}h1{font-size:clamp(26px,3vw,36px);margin:22px 0 0}h2{font-size:22px;margin:0 0 12px}p{margin:6px 0 14px}section,aside{background:white;padding:22px;border:1px solid #ddd;margin:20px 0}form{margin-top:12px}.cols,aside{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}aside div{border-left:3px solid #aa1826;padding-left:16px}strong{font-size:27px;display:block}label,summary{display:block;cursor:pointer}summary{font-weight:bold;color:#ab1526}summary:before{content:'＋　'}details[open]>summary:before{content:'－　'}small,footer{color:#566471;font-size:14px}button,select,input{max-width:100%;border:1px solid #c5c9cd;border-radius:5px;padding:8px 10px;background:white;color:inherit;font:inherit}button,select{cursor:pointer}button.primary{background:#ae1827;color:white;border-color:#ae1827}button:disabled{opacity:.45;cursor:default}button:hover{border-color:#a71929}label input,label select{display:block;width:100%;margin-top:4px}.zone{padding:16px;background:#f4f6f7;margin:14px 0}output{display:block;margin:10px 0;white-space:pre-line;font-weight:bold}.warning{background:#fff4e8;color:#7c4712;border-left:4px solid #da912a;padding:12px 16px}table{width:100%;text-align:left;border-collapse:collapse}td,th{padding:10px;border-bottom:1px solid #e2e5e8}tr:last-child td{border-bottom:0}th{font-size:14px;color:#5c6570}.scroll{overflow:auto}progress{width:100%;accent-color:#b21725}#watch{font:600 26px monospace;color:#ae1827}#lotlist a{display:inline-block;margin:5px}#bars{display:flex;align-items:end;gap:5px;height:96px;margin-bottom:10px}#bars div{display:flex;gap:1px;align-items:end;flex:1;height:100%}#bars span{display:block;flex:1;background:#757e8b}#bars span+span{background:#b21725}#pilot input[type=number]{max-width:150px}[hidden]{display:none!important}@media(max-width:710px){.cols,aside{grid-template-columns:1fr;gap:12px}section,main{padding:14px}.scroll table{min-width:520px}aside{padding:16px}}@media print{nav,#lot,#pilot,button,form{display:none}section{break-inside:avoid}}
</style>
<main><header><b>工单智检　/　验证中心</b><nav id=links><a href="/">工作台</a><a href="/factory">钢板划伤</a><a href="/pairs">背光钣金</a></nav></header>
<h1>换一条产线，还能检出划伤吗？</h1>
<p>用东北大学 NEU-CLS 热轧钢板数据，复核在冷轧图片上训练的模型。两套模型对同一批 1,070 张图独立打分。</p>
<aside><div>直接套用冷轧模型<strong>0 / 180</strong>划伤全部漏掉，另有 6 张误报</div><div>热轧样本重新训练<strong>180 / 180</strong>另有 1 张其他缺陷被误报</div><div>现场人工节省<strong id=top>尚无配对结果</strong><span id=sub>与下方程序耗时分开核算</span></div></aside>
<nav id=jump><a href="#transfer">第二套热轧测试</a><a href="#check">新工位自测</a><a href="#speed">等待时间对照</a><a href="#lot">批量建单</a><a href="#pilot">现场配对计时</a></nav>
<section><h2>热轧样本的结果</h2><div class=scroll><table><thead><tr><th>模型与阈值</th><th>提示划伤</th><th>漏判</th><th>误报其他缺陷</th><th>未误报</th></tr></thead><tbody><tr><td>原冷轧模型 · 0.74</td><td>0</td><td>180</td><td>0</td><td>890</td></tr><tr><td>原冷轧模型 · 0.43</td><td>0</td><td>180</td><td>6</td><td>884</td></tr><tr><td>热轧重新训练 · 0.45</td><td>180</td><td>0</td><td>1</td><td>889</td></tr></tbody></table></div>
<p class=warning>热轧样本均为缺陷图。重训结果只适用于该数据集。原冷轧模型无法直接用于热轧工位，当前程序不会据此自动放行。</p>
<details><summary>核对划分、样本分数与误报编号</summary><p>原始 1,800 张。按各类编号划分，去除 15 张重复或跨组近似图，得到训练 360 张、校准 355 张和留出 1,070 张。只有前两个分组用于适配。编号不能证明真实的生产批次。唯一误报为夹杂图 In_273.bmp。</p>
<div class=row><label>留出样本<select id=example></select></label><span id=scores></span><button id=ex>下载全部分数 CSV</button></div></details></section>
<section id=transfer><h2>同是热轧钢板，换一套图像会怎样？</h2>
<p>把上一组训练好的模型和 0.45 阈值固定，直接测试 X-SDD 全部 1,360 张图。134 张划伤只检出 96 张，漏掉 38 张，另有 107 张其他缺陷被误报。</p>
<p><b>在相同的 814 张留出图上对照</b>　81 张划伤，733 张其他缺陷。</p>
<div class=scroll><table><thead><tr><th>模型来源</th><th>检出</th><th>漏检</th><th>误报</th><th>召回率</th><th>精确率</th></tr></thead><tbody>
<tr><td>NEU-CLS · 0.45</td><td>68</td><td>13</td><td>55</td><td>84.0%</td><td>55.3%</td></tr>
<tr><td>NEU-CLS 仅调阈值 · 0.16</td><td>81</td><td>0</td><td>355</td><td>100%</td><td>18.6%</td></tr>
<tr><td>X-SDD 重训 · 0.40</td><td>80</td><td><b>1</b></td><td>7</td><td>98.8%</td><td>92.0%</td></tr></tbody></table></div>
<p class=warning>只调阈值会多提示 349 张，其中多检出 1 张划伤。重训仍漏掉 4094.jpg，得分 0.369，低于 0.40。这两套数据均无正常件，不能估计良品误报率，也无法证明独立工厂已验收。</p>
<details><summary>查看 8 个错误样本和原始分数</summary><p>按类和文件名分组，排除 9 张重复或跨组近似图。训练 268 张、校准 269 张、留出 814 张。固定模型全量测试与留出对照有样本重叠，不能相加。</p><div class=scroll><table><thead><tr><th>文件名</th><th>原始类别</th><th>原模型</th><th>重训</th><th>结果</th></tr></thead><tbody id=misses></tbody></table></div><div class=row><a href="https://www.mdpi.com/2073-8994/13/4/706">Feng 等 · X-SDD 数据说明</a><button id=exportCross>下载 1,360 张逐图结果</button></div></details></section>
<section><h2>厂内试用，一台电脑即可完成</h2><p>直接粘贴一份脱敏表。两人交叉使用日常工具和预填功能，第三人核实错项和额外准备时间。先用 6 对确认流程，正式对照另取 30 对。可打印签认单。</p><a href="visit.html">进入单机试用 →</a></section>
<section><h2>两台电脑分别核对同一批尺寸表</h2><p>用两台电脑分别打开计时页，导入同一批 30 份脱敏检测表。两人交叉完成手填和自动预填，提交时记录答案和用时。独立复核人用源表重算错误。数据只在本机处理。</p><a href="field.html">打开双人计时页 →</a>　<small>仅测表格核对，完整工单请用下方现场配对计时。</small></section>
<section id=check><h2>新工位自测</h2>
<p>先由复核人核定标签，再用固定规则一次性评分。只在本机处理，不调用主站，不保存图片。任意文件名、标签和来源均不得含个人信息或商业秘密。</p>
<form id=checkform><div class=cols><label>选择既有规则<select name=mode><option value=strip>冷轧划伤 · 400 × 400</option><option value=fixture>相机 724 · 背光裂纹</option></select></label>
<label>脱敏图片<input type=file name=file required multiple accept=".jpg,.jpeg,.bmp,.png"></label><label>标注表<input type=file name=labels required accept=".csv"></label></div>
<small>1–60 张，总计小于 5 MB。标注表两列为 file 和 label，阳性填 1，其他填 0。文件名只用英文字母、数字、点、下划线或连字符。背光工位限 700 × 250 或 2800 × 1000 同工装图。</small>
<div class=row><button type=button id=tpl>下载标注空表</button><button class=primary>核验并评分</button></div></form><output id=checkmsg></output><button id=saveCheck hidden>下载逐图核验记录</button></section>
<section id=speed><h2>同样建 30 张待复核工单，程序少等多久？</h2><div id=bars></div>
<p id=runtime></p><small>灰色为逐张，红色为批量。20 轮配对测试，交替执行顺序，预热不计。使用相同的 30 张背光图，临时数据库内比对工单内容。无网络推理，不计上传选图或人工审核。</small>
<p>单次提交可代替 30 次逐张提交。仍需复核 30 张工单，实际省下的人工操作时间待计时。</p><button id=saveTime>导出 20 轮原始耗时</button></section>
<section id=lot><h2>背光钣金批量建单</h2><p>限同工装相机 724。按选择顺序自动编号，校验通过才一起保存。每张图均进入待复核，已使用的批量批号不会重复写入。</p>
<form id=lotform><div class=cols><label>脱敏批号<input name=batch required maxlength=24 placeholder="例如 LOT-202"></label><label>1–30 张同机位图<input name=file type=file multiple required accept=".png,.jpg,.jpeg"></label><label>工装确认<select name=fixture required><option value="">请核实机位</option><option value=on>已核实同一工装和机位</option></select></label></div>
<p><small>本地批量模式仅做定位和亮度分析，脱敏缩略图与记录存入本机数据库。整批小于 5 MB，PNG 或 JPEG。</small></p><button class=primary>校验并建立待复核工单</button></form><output id=lotmsg></output><div id=lotlist></div></section>
<section id=pilot><h2>现场配对计时</h2><p>每份工单由两位人员分别完成原流程和辅助流程，复判人按预定答案独立评分。两种流程都从收到材料开始，到完整草稿提交结束，包含读图、上传、等待、核对和纠错。不得用于真实放行。</p>
<div class=zone><div class=row><label>试点代号<input id=trial placeholder="匿名代号，例 YC01" maxlength=24></label><button id=open>打开或新建试点</button><a href="/" target="_blank" rel="noopener">另开工作台 ↗</a></div><small>只填代号，计时保存在当前电脑，刷新后打开相同代号可继续。各代号独立，演练和正式试点应分开。记录不做身份认证。</small></div>
<div id=panel hidden><div class=row><b id=status></b><a id=export>导出逐项时间与复判 CSV</a></div><progress id=progress max=30 value=0></progress>
<div class=cols><label>工单<select id=sample></select></label><label>流程和人员<select id=arm></select></label><label>事先确定必填数<input type=number min=1 max=200 step=1 id=n></label></div>
<div class="zone row"><span id=watch>00:00:00</span><span id=state></span><button id=start class=primary>开始计时</button><button id=stop>提交草稿并停止</button></div>
<form id=review hidden><div class=cols><label>漏填字段数<input required type=number min=0 id=miss></label><label>模拟错误放行<select id=unsafe required><option value="">请复判</option><option value=0>未发现</option><option value=1>存在错误</option></select></label><label>独立复判人代号<input required id=reviewer placeholder="不能使用 A 或 B" maxlength=24></label></div><button>保存复判</button></form>
<output id=result></output></div><output id=timemsg></output><small>30 对全部完成后计算逐单耗时差的中位数、按工单重抽样的 95% 区间、净秒数、漏填率和新增误放。计时不可暂停或覆盖。误操作另开代号，保留原记录和排除理由。无法确认来源时只能作演练。</small></section>
<footer>热轧图像来源为 <a href="https://faculty.neu.edu.cn/songkechen/zh_CN/zdylm/263270/list/index.htm">Kechen Song 与 Yunhui Yan · NEU-CLS</a>。仅提供计算结果。背光图像来自 <a href="https://doi.org/10.5281/zenodo.18731788">Pasanisi 与 Consorzio Intellimech（CC BY 4.0）</a>。本页不代表任何工厂或主办方的认可。</footer></main>
<script>
const evidence=DATA_HERE
const $=id=>document.getElementById(id),local=location.origin==='http://127.0.0.1:5189'
for(let id of ['links','jump','lot','pilot','check'])$(id).hidden=!local
function csv(name,a){let b=new Blob(['\ufeff'+a.map(row=>row.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),link=document.createElement('a');link.href=URL.createObjectURL(b);link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1500)}
let test=evidence.ext.rows.filter(x=>x.split==='test')
for(let r of test)$('example').add(new Option(r.file,r.file))
$('example').value='In_273.bmp'
$('example').onchange=()=>{let r=test.find(x=>x.file===$('example').value);$('scores').textContent='冷轧 '+r.fixed.toFixed(4)+'　热轧 '+r.local.toFixed(4)+'　标注 '+(r.y?'划伤':'其他缺陷')};$('example').onchange()
const xx=evidence.cross.rows
for(const x of xx.filter(x=>x.split==='test'&&!!x.y!==(x.local>=evidence.cross.refit.t))){let r=$('misses').insertRow();for(let c of [x.file,x.kind,x.fixed.toFixed(3),x.local.toFixed(3),x.y?'漏检':'误报'])r.insertCell().textContent=c}
$('exportCross').onclick=()=>csv('X-SDD.csv',[['file','type','split','scratch','fixed','local'],...xx.map(x=>[x.file,x.kind,x.split,x.y,x.fixed,x.local])])
$('ex').onclick=()=>csv('NEU-scores.csv',[['file','split','scratch','fixed','local'],...evidence.ext.rows.map(x=>[x.file,x.split,x.y,x.fixed,x.local])])
let sp=evidence.speed,med=sp.summary
$('runtime').textContent='逐张中位数 '+med.single.median.toFixed(1)+' 毫秒，批量 '+med.batch.median.toFixed(1)+' 毫秒。每批差值中位数 '+med.diff.median.toFixed(1)+' 毫秒，'+med.wins+' / 20 轮批量更快。'
let max=Math.max(...sp.runs.flatMap(x=>[x.single,x.batch]))
for(let x of sp.runs){let bar=document.createElement('div');bar.title=x.run+'　'+x.single+' / '+x.batch+' ms';for(let k of ['single','batch']){let col=document.createElement('span');col.style.height=100*x[k]/max+'%';bar.appendChild(col)}$('bars').appendChild(bar)}
$('saveTime').onclick=()=>csv('paired-ms.csv',[['run','first','single_ms','batch_ms','delta_ms','digest'],...sp.runs.map(x=>[x.run,x.first,x.single,x.batch,x.diff,x.digest])])
$('tpl').onclick=()=>{let a=Array.from($('checkform').elements.file.files);csv('labels.csv',[['file','label'],...a.filter(f=>/^[a-z0-9][a-z0-9_.-]{0,90}$/i.test(f.name)).map(f=>[f.name,''])])}
async function post(path,body){let h={'X-QC':'1'};if(!(body instanceof FormData)){h['Content-Type']='application/json';body=JSON.stringify(body)}let r=await fetch(path,{method:'POST',body,headers:h});let v=await r.json().catch(()=>({}));if(!r.ok)throw Error(v.error||(r.status===409?'状态已变更、重复计时或必填数不一致，请重新打开试点核对。':'请核对文件大小、格式、输入值和人员代号。'));return v}
for(let type of ['lot','check'])$(type+'form').onsubmit=async e=>{e.preventDefault();let f=e.target,b=f.querySelector('button.primary'),out=$(type+'msg');b.disabled=true;out.textContent='正在本机核验…';$('saveCheck').hidden=true;$('lotlist').replaceChildren()
try{let fd=new FormData(f);if([...fd.values()].reduce((s,v)=>s+(v.size||0),0)>5000000)throw Error('本批超过 5 MB，请分批。')
if(type==='lot'){let a=await post('/pairs/batch',fd);out.textContent='已建立 '+a.length+' 张待复核工单';for(let r of a){let link=document.createElement('a');link.href='/#'+r.id;link.textContent=r.batch;link.target='_blank';$('lotlist').appendChild(link)}}else{
let v=await post('/trial/check',fd),c=v.counts;out.textContent='阳性 '+v.positive+' 张，阴性 '+v.negative+' 张。检出 '+c.tp+'，漏判 '+c.fn+'，误报 '+c.fp+'，未误报 '+c.tn+'，需重拍 '+c.retake+'。重拍不计正确。\n'+v.scope+'。'
$('saveCheck').hidden=false;$('saveCheck').onclick=()=>csv('local-check.csv',[['file','label','score','outcome','mode','threshold','sha256'],...v.rows.map(x=>[x.file,x.label,x.score,x.outcome,v.mode,v.threshold,x.sha256])])}}catch(err){out.textContent=err.message}finally{b.disabled=false}}
let active='',data=null,at=0,live=null,busy=false
const fmt=s=>Number(s).toFixed(2)
function update(){
 let key=$('sample').value,arm=Number($('arm').value||0),p=data.plan[key]
 $('arm').replaceChildren(new Option('原流程 · '+p[0],'0'),new Option('辅助流程 · '+p[1],'1'));$('arm').value=String(arm)
 live=data.rows.find(x=>x.sample===key&&x.arm===arm)
 let other=data.rows.find(x=>x.sample===key)
 $('n').value=other?.n||'';$('n').disabled=!!other
 $('start').disabled=!!live;$('stop').disabled=!live||!!live.ended;$('review').hidden=!live?.ended||live.unsafe!==null
 $('miss').value='';$('unsafe').value='';$('state').textContent=!live?'待开始':!live.ended?'计时中':live.unsafe===null?'待独立复判':'已复判，记录锁定'
 tick()
}
function tick(){let ms=live?((live.ended||data.time+performance.now()-at)-live.started):0;let s=Math.max(0,Math.floor(ms/1000));$('watch').textContent=[Math.floor(s/3600),Math.floor(s/60)%60,s%60].map(x=>String(x).padStart(2,'0')).join(':')}
setInterval(tick,500)
async function sync(op){
 if(busy)return;busy=true;$('timemsg').textContent=''
 try{
 let trial=$('trial').value.trim();if(!/^[a-z0-9][a-z0-9_-]{0,23}$/i.test(trial))throw Error('请输入 1–24 位英文、数字、下划线或连字符组成的代号，以字母或数字开头。')
 if(op!=='view'&&active!==trial)throw Error('请先打开试点。')
 let x=await post('/trial/time',{trial,op,sample:$('sample').value,arm:Number($('arm').value),n:Number($('n').value),missed:Number($('miss').value),unsafe:Number($('unsafe').value),reviewer:$('reviewer').value})
 data=x;at=performance.now();let old=active===trial?$('sample').value:'';active=trial;$('panel').hidden=false;$('export').href='/trial/export/'+trial
 $('sample').replaceChildren(...Object.keys(x.plan).map(k=>new Option(k+' · 已复判 '+x.rows.filter(a=>a.sample===k&&a.unsafe!==null).length+'/2',k)));if(old)$('sample').value=old
 let s=x.summary;$('progress').value=s.count;$('status').textContent=trial+'　'+s.count+' / 30 对完成'
 $('top').textContent=s.ready?fmt(s.seconds)+' 秒 / 单':'尚无配对结果';$('sub').textContent=s.ready?'当前试点自录中位差，来源待核':'不完整试点不估计节省'
 $('result').textContent=s.ready?'原流程中位 '+fmt(s.before.median)+' 秒，辅助中位 '+fmt(s.after.median)+' 秒。逐单节省中位 '+fmt(s.seconds)+' 秒，95% 区间 '+s.interval.map(fmt).join(' 至 ')+' 秒。合计净节省 '+fmt(s.net)+' 秒，'+s.faster+' 张更快。\n漏填率 '+fmt(s.before.miss*100)+'% → '+fmt(s.after.miss*100)+'%。模拟错误放行 '+s.before.bad+' → '+s.after.bad+'，新增 '+(s.new_errors.join('、')||'无')+'。\n'+(s.signal?'自录数据出现提速信号，仍需独立核查。':'未满足提速和质量条件，先复盘。'):'尚未完成 30 对及独立复判，不显示人工节省。'
 update()
 }catch(e){$('timemsg').textContent=e.message}finally{busy=false}}
$('open').onclick=()=>sync('view');$('trial').oninput=()=>{$('panel').hidden=true;$('top').textContent='尚无配对结果';$('sub').textContent='请打开对应试点'}
$('sample').onchange=$('arm').onchange=update;$('start').onclick=()=>sync('start');$('stop').onclick=()=>sync('stop');$('review').onsubmit=e=>{e.preventDefault();sync('assess')}
</script></html>
