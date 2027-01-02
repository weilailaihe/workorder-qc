from protocol import *
import html
from pathlib import Path
import shutil
web=H/'web';F=H/'proof'
BASE='https://github.com/weilailaihe/workorder-qc/tree/main/v23'
def make():
 a=get(F/'answers.json');q=get(F/'questions.json');pr=get(F/'predictions.json')
 s=get(F/'score.json');t=get(F/'shift-score.json')
 assert all(s['gates'].values())and s['online']['correct']==4767 and s['offline']['correct']==4539
 calls={i:x for x in get(F/'receipts.json')if x['kind']=='main'for i in x['indices']}
 rows=[]
 for i in sorted(range(len(a)),key=lambda i:(a[i]['y']==pr[i]['code'][2],a[i]['y']==pr[i]['local'][2],i)):
    p,r,o=pr[i],a[i],q[i]
    n=o['notes'][p['line']-1];x=calls[i]
    rows.append([o['id'],TASKS[o['kind']],n['text'],r['fact'],r['y'],p['direct'],p['code'][2],p['local'][2],n['source'],n['seq'],r['group'],x['receipt']['tail'],x['indices'].index(i)+1,o['lot'],o['part'],o['rev']])
 shell="""<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>工单智检 · 验收记录</title><style>body{font:16px/1.6 'Microsoft YaHei',sans-serif;color:#222933;background:#f4f5f6;margin:0}header,main{max-width:1100px;margin:auto;padding:18px}header{display:flex;flex-wrap:wrap;gap:22px;align-items:center}header strong,a,b,h1 span{color:#971d32}a{text-decoration:underline;text-underline-offset:4px}section{background:white;border:1px solid #dcdfe3;padding:20px 26px;margin:0 0 22px;border-radius:10px}h1,h2,p{margin:6px 0 14px}h1{font-size:30px}h2{font-size:23px}small,.muted{color:#545d67}summary{cursor:pointer;color:#981e33;font-weight:bold}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:9px 12px;text-align:left;border-bottom:1px solid #dee0e4}th{background:#f6f6f6}tr:last-child td{background:#fef2f2;font-weight:600;color:#8d1d30}button,input,select{max-width:100%;font:inherit;border:1px solid #c6cbd1;color:inherit;background:white;padding:7px;border-radius:6px;margin:3px}button{cursor:pointer;color:#922139}.box{overflow:auto;margin:12px 0}.box table{min-width:635px}#record{border-left:4px solid #a32035;padding:8px 14px;background:#faf6f5;margin-top:12px}code{overflow-wrap:anywhere}.tag{color:#932438;font-weight:bold}.grade{display:grid;grid-template-columns:1fr 1fr 1fr;gap:18px;margin:20px 0}.grade div{border-left:3px solid #a31e30;padding-left:16px}.grade strong{display:block;font-size:28px}nav{display:flex;flex-wrap:wrap;gap:16px} @media(max-width:690px){header,main{padding:10px}section{padding:14px}.grade{grid-template-columns:1fr;gap:8px}.grade strong{font-size:20px}h1{font-size:23px}}</style></head><body><header><strong>工单智检　v23.0</strong><a href="index.html">单据核验</a><a href="trace.html">七表追溯</a><a href="inspect.html">核对 192 份原件</a><a href="review.html">验收记录</a><a href="video.html">演示视频</a><a href="pitch.pptx">路演 PPT</a><a href="#BASE">复算源码</a></header><main>"""
 def page(name,body):
    (web/(name+'.html')).write_text((shell+body+'</main></body></html>').replace('#BASE',BASE),'utf8')
 page('review',"""<section id="head"><small>内部受控模拟　/　最终冻结确认　/　2027 年 1 月 2 日</small>
<h1>模型能读原文，<span>哪份原件才属于这件产品？</span></h1>
<p>同一模型读已定位的凭证时，协作与直判同分。混入相邻工件、旧版本和其他工位记录后，差异出现在原件选择上。</p>
<div class="grade"><div>协作三分类<strong>4,767 / 4,800</strong>另有 33 单判错</div><div>离线三分类<strong>4,539 / 4,800</strong>261 单额外待核</div><div>计量与追溯<strong>4,800 / 4,800</strong>28,806 行测量</div></div>
<div class="box"><table><tr><th>给每个问题的凭证数</th><th>模型直接找原件并判断</th><th>程序先定位，模型判断</th></tr><tr><td>32 份</td><td>21 / 24</td><td>24 / 24</td></tr><tr><td>192 份</td><td>8 / 24</td><td>24 / 24</td></tr></table></div>
<small>仅限抽取的同一组 24 单。正确必须同时选中原件并判对语义。程序精确匹配批次、工位、件号、修订号后取最新序号。可编程的 Excel 流程也能实现这一筛选。</small></section>
<section id="cases"><h2>逐单查看原文和错例</h2><p>齐表示凭证条件具备，缺表示有明确未满足项，查表示尚不能确定。任一结果都不能放行产品。</p>
<select id="filter" aria-label="结果筛选"><option value="cloud">协作错例</option><option value="local">离线错例</option><option value="all">全部工单</option></select><input type="search" placeholder="件号、工单号、主题或原文" id="term" aria-label="检索工单"><button id="goBack">上一单</button><button id="goNext">下一单</button> <span id="num"></span><div id="record" aria-live="polite"></div>
<p class="muted">标准答案由预设事件产生。改写核查仍可能保留歧义。下方保留全部原始成绩，不按复盘意见重标。</p></section>
<section><h2>三轮首次成绩与修后回归</h2>
<div class="box"><table><tr><th>每轮各 4,800 单</th><th>直判</th><th>协作</th><th>离线</th><th>协作 / 离线误齐</th><th>配对下界</th></tr><tr><td>首轮</td><td>4,800</td><td>4,709</td><td>4,361</td><td>0 / 110</td><td>−5.80 个百分点</td></tr><tr><td>第二轮</td><td>4,796</td><td>4,753</td><td>4,642</td><td>1 / 0</td><td>−2.51 个百分点</td></tr><tr><td>最终确认</td><td>4,767</td><td>4,767</td><td>4,539</td><td>0 / 0</td><td>0 个百分点</td></tr></table></div>
<p>首轮遗漏登记失败，还把分箱数量不同当作冲突。第二轮仍有 43 单额外待核，模型把“签署验证不通过”误判为齐。修复后，旧两轮协作回放分别为 4,800 和 4,790 单正确。<a href="index.html?case=10&mode=replay&tab=2">查看第二轮误齐与修后处理</a></p>
<p>最终协作错例中，27 单应缺判查，5 单应查判缺，1 单应齐判缺。在 3,200 单非齐样本中，协作和离线误齐均为 0。离线把 261 单明确答案转待查，占 3,200 单明确答案的 8.16%。本轮没有触发追加复核。</p>
<details><summary>查看六项门槛、样本相关性和成本</summary>
<p>每轮含隔离、签批、复验、让步四个主题，每个主题的齐、缺、查各 400 单。每类一半是程序事实陈述，另一半由同一平台模型改写，按原始事件计分。训练、出题、判定使用同一模型生态，存在共同偏差。最终 4,800 句文本互异，数字归一后只有 1,442 个主题与句型组合，不能视为 4,800 个独立场景。</p>
<p>离线正确率 ≥ 80%，额外待核 ≤ 20%，计量和追溯全部一致，无效响应 ≤ 0.5%，协作误齐不高于直判，协作相对直判的 95% 配对区间下界 ≥ −1 个百分点。按 48 个情景组重抽样 10,000 次。前两轮未过最后一项，最终同题逐单结果相同，区间为 [0,0]，不代表未知场景没有风险。</p>
<p>最终批量判断 80 次，60 单一批，按回执估算共 0.22673 元。另抽 120 单逐次请求，答对 118 单，调用中位 1.79 秒，P95 为 3.57 秒，合计 0.03472 元。两种调用方式有 2 单结论不同。均未计入人工、部署或重试成本。</p></details></section>
<section><h2>现有脚本能做到哪一步？</h2><p>同一万行样例中，Excel、Excel 加模型、Excel 加模型及脚本、工单智检均找到 42 件。语义部分另用 108 道已知题，共享模型回执的后三组均答对 107 题。纯表格无语义输出。</p><p>对每件分别修改读数、库存编号、签批编号、采集编号，按预设岗位应重开合计 408 项。整件重置多开 252 项。支持岗位规则的脚本与本产品均精确重开 408 项。批量测试限标识与范围稳定的四种修改，不含人工操作时间。</p>
<p>产品将范围增减、分派、凭证变更和版本恢复连成操作流程。若现有工具已能满足交接要求，先比较维护成本再决定是否替换。</p>
<nav><a href="wide.html">2,496 份原件与量具追查</a><a href="benchmark.xlsx">下载公式表</a><a href="seven.zip">下载七表样例</a><a href="trace.html">试改原件</a><a href="study.html">人工对照计时</a><a href="index.html?tab=4">保本试算</a></nav></section>
<section><h2>复算与证据边界</h2><p>预先冻结程序，再生成事件、封存题目和标准答案、锁定预测及补充试验，最后开卷。本地摘要用于核对文件是否一致，无第三方时间戳或企业背书。GitHub Pages 默认离线推理与真实回执回放。新调用须下载本地服务并自行配置专用凭据。</p><p>正式模型为 <code>hackathon/DeepSeek-V4.1-Flash-1214</code>。OpenCSG 网关调用成功与赛区主账号认定分开核实。无真实企业、签批权限或工程师工时证明。生成式 AI 用于研发、模拟材料改写、核验和讲解。</p><nav><a href="#BASE/proof">最终冻结记录</a><a href="#BASE/first/proof">首轮</a><a href="#BASE/second/proof">第二轮</a><a href="ledger.html">历史结果</a></nav></section>
<script>
const all=__ROWS__,g=id=>document.getElementById(id);let result=[],k=0;
function render(){
g('num').textContent=result.length?(k+1)+' / '+result.length:'无匹配';
const area=g('record');area.replaceChildren();if(!result.length)return;const r=result[k];
for(const [t,v]of [['b',r[0]+'　'+r[1]+'　标准 '+r[4]+'　直判 '+r[5]+'　协作 '+r[6]+'　离线 '+r[7]],['p','当前原件　'+r[2]],['p','出题事实　'+r[3]],['small',[r[13],r[14],r[15],r[8],'登记序 '+r[9],'情景 '+r[10],'回执尾号 '+r[11],'批内第 '+r[12]+' 单'].join('  /  ')]]){
const x=document.createElement(t);x.textContent=v;area.append(x)}
}
function refresh(){const s=g('filter').value,t=g('term').value.trim().toLowerCase();k=0;result=all.filter(r=>(s==='all'||r[s==='cloud'?6:7]!==r[4])&&r.join(' ').toLowerCase().includes(t));render()}
g('goBack').onclick=()=>{if(result.length)k=(k+result.length-1)%result.length;render()};
g('goNext').onclick=()=>{if(result.length)k=(k+1)%result.length;render()};
g('filter').onchange=refresh;g('term').oninput=refresh;refresh()</script>""".replace('__ROWS__',compact(rows).replace('<',r'\u003c')))
 page('video','''<section><h1>一件数据改了，谁要重新核对？</h1><video style="width:100%" controls playsinline preload="metadata" src="demo.mp4"><track default kind="subtitles" src="captions.vtt" srclang="zh" label="普通话"></video><p>90 秒 · 冻结版程序视图编排 · 模拟工单 · 实测回执回放 · 合成中文旁白</p><nav><a href="wide.html">批量实测</a><a href="demo.mp4">下载视频</a><a href="captions.srt">字幕</a><a href="trace.html">打开交互样例</a></nav></section>'''.replace('track default','track'))
 page('ledger','''<section><h1>历史材料只做回归</h1><p>六轮历史共 1,200 份工单，复查了数值边界，未将旧 8D 草稿判断并入本轮。v21 三组各 500 单，当前离线语义回放答对 422、395 和 412 单，仍有 4 次误齐。</p><p>v22 首批 72 题和第二批 108 题，当前离线回放答对 48 和 84 题。108 题逐单调用答对 107 题。全部 35 个齐全建议强制再核，会额外增加 26 个待核，因此仅在人工选择时复核。</p><p><a href="review.html">查看新验收</a>　<a href="https://github.com/weilailaihe/workorder-qc/tree/main/v22">v22 历史证据</a></p></section>''')
 page('audit','''<section><h1>从测量值回到原件</h1><p>包含 50,000 行测量的四时窗压力样例里，命中 13,527 行，另有 125 行不能排除。24 行缺少批件信息，两类异常存在重叠。Python 参考实现与主程序的追查工件集合差异为零。另做 36 组顺序及单位变换，4,554 个测量点的九项比对无差异。</p><p><a href="review.html">验收与错例</a>　<a href="#BASE">查看运行说明</a></p></section>''')
 shutil.copy2(H/'private/对照.xlsx',web/'benchmark.xlsx')
if __name__=='__main__':make()
