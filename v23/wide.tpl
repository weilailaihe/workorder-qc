<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>工单智检 · 批量复核实测</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f5f7;font:16px/1.65 "Microsoft YaHei",sans-serif;color:#202935;--red:#9a1930;--green:#186758}main,header{max-width:1160px;padding:20px;margin:auto}header,nav,.row{display:flex;align-items:center;gap:15px;flex-wrap:wrap}header{justify-content:space-between}a,b,summary{color:var(--red)}a{text-underline-offset:5px}p,small{color:#4c5564}p{margin:10px 0 16px}h1{font-size:clamp(27px,3.4vw,40px);line-height:1.3;margin:6px 0 15px}h2{font-size:24px;line-height:1.35;margin:8px 0 16px}h3{font-size:17px}section{background:#fff;padding:24px 28px;margin:14px 0 24px;border:1px solid #d8dee4;border-radius:12px}section:first-of-type{border-top:5px solid var(--red)}.bar{display:grid;grid-template-columns:220px 1fr 190px;gap:15px;align-items:center;margin:12px 0}.bar span{background:#edf0f2;height:18px;border-radius:3px;overflow:hidden}.bar i{display:block;height:100%;background:#657889}.bar:last-child i{background:var(--red)}.bar strong{font-variant-numeric:tabular-nums;text-align:right}.cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}article{background:#f5f6f7;border-top:4px solid #71848c;padding:16px;overflow-wrap:anywhere}article.ok{border-color:var(--green);background:#f3faf8}article.no{border-color:var(--red);background:#fff6f5}article.ok b,.good{color:var(--green)}article b{display:block;font-size:20px}button,select,input,textarea{font:inherit;color:#232b35;border:1px solid #bbc4cd;background:white;max-width:100%;padding:6px 12px;border-radius:6px}button,summary{cursor:pointer}button:hover,.primary{background:var(--red);color:#fff}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap}th,td{text-align:left;padding:11px 15px;border-bottom:1px solid #d9dee4;font-variant-numeric:tabular-nums}th{background:#f0f2f4}output{display:block;border-left:3px solid var(--red);padding:12px 18px;margin:14px 0;overflow-wrap:anywhere;background:#f6f7f9}textarea{width:100%;height:140px}details{margin:16px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere}.num{font-size:25px;font-weight:bold;display:block}.fine{font-size:14px;color:#536071}.text{font-size:18px;background:#f6f7f8;padding:16px;margin:12px 0}.help{max-width:920px}footer{font-size:14px;color:#5b6572}@media(max-width:740px){main,header{padding:12px}section{padding:18px 14px}.cols{grid-template-columns:1fr}.bar{grid-template-columns:1fr 1fr;gap:5px}.bar span{grid-row:2;grid-column:1 / 3}.bar strong{font-size:14px}.row,nav{gap:9px}td,th{padding:7px}h2{font-size:21px}}
</style></head>
<body><header><strong>工单智检　/　方案对照</strong><nav><a href="index.html">核验工作台</a><a href="trace.html#drill">模拟接班</a><a href="review.html">原始验收</a><a href="inspect.html#cost">采购测算</a></nav></header>
<main><small>补充实验　·　模拟材料　·　实际模型回执</small>
<h1>把原件排好序，模型还会选错吗？</h1>
<p class="help">每包混入 2,496 份原件，一次查询 6 张工单。把同一模型的混排和排序结果放在一起，再看程序先按批号、工位、件号和修订号取最新原件后，哪些错误还会保留。</p>
<nav aria-label="页内导航"><a href="#examples">逐单看原件</a><a href="#matched">同批次对照</a><a href="#strong">思考模式错例</a><a href="#sensors">量具抽查</a><a href="#tool">试查自己的材料</a></nav><section><h2>必须找对原件，也要读对内容</h2><div id="bars"></div>
<p id="basis"></p><div id="table" class="scroll"></div>
<p class="fine">误齐指标准为缺或待查，却给出齐全的建议。所有方案都没有放行权。程序定位后的第一组对照沿用此前同一原文的 60 单批量模型回执，批次大小不同。下方另有统一每次 6 单的实测。</p>
<details><summary>查看原件位置、分类和统计范围</summary><div class="scroll" id="topic"></div><div class="scroll" id="location"></div><p id="interval"></p></details></section>
<section id="examples"><h2>抽一单，看错误发生在哪一步</h2>
<div class="row"><select id="filter" aria-label="筛选案例"><option value="saved">排序后仍选错</option><option value="lucky">选错原件但碰巧同结论</option><option value="loss">程序定位后仍出错</option><option value="paired">每次查 6 单的四组对照</option><option value="gain6">预选原件答对，排序整包答错</option><option value="drop6">预选原件答错，排序整包答对</option><option value="lost6">只给最新原件仍判错</option><option value="all">全部配对工单</option></select><input id="search" placeholder="工单号或件号" aria-label="按工单号或件号查找"><button id="prev">上一单</button><button id="next">下一单</button><b id="num"></b></div>
<div id="detail" aria-live="polite"></div><p class="fine">判断依据来自受控出题事件。界面只回放已取得的回执，不发送请求。齐、缺、查分别表示证据齐全、存在明确缺项、暂时无法确定。</p>
</section>
<section id="matched"><h2>每次都查 6 单，改变交给模型的凭证数量</h2>
<p id="controlIntro"></p><div class="scroll" id="controls"></div><p id="contrast"></p><button id="pick6">核对这批原始答复</button><p class="fine">每种方式均使用同一黑客松模型。耗时为单个请求的墙钟时间，费用由输入、输出和缓存用量估算，不含工程部署与人工复核。</p></section>
<section id="strong" hidden><small>同一批件，普通模式与思考模式对照</small>
<h2 id="strongTitle"></h2><p id="strongDesc"></p>
<div id="twin" class="scroll"></div><p id="bounds"></p>
<div id="strongRows" class="scroll"></div><p id="strongVerdict"></p>
<p class="fine">这是从错例中挑出的演示案例。表中 1 表示需要追查，0 表示本次条件未命中。追查和放行由不同流程负责。完整配对和成本见下方。</p>
<article id="replayPlace"></article></section>
<section id="sensors"><h2>同一个件号换了批次，能分清吗？</h2>
<p id="spotIntro"></p><div id="spotGrid" class="scroll"></div><p class="fine">先看每张表的八件是否都判对，再看漏追和误追。未判定单列。刻意选择时窗端点和跨批重号等情形，不能外推实际缺陷率。</p>
<div id="spotExample"></div>
<article id="live" hidden><h3>现场试一次跨批重号</h3><p id="before"></p>
<label>选择替代读数 <select id="pickReading">
<option value="20.004,mm">20.004 毫米，低于下限</option>
<option value="20004,um">20004 微米，等效读数</option>
<option value="20.005,mm">20.005 毫米，正好触限</option>
<option value="20.014,mm">20.014 毫米，范围内</option>
<option value="20.014,">20.014，未标单位</option>
</select></label> <button class="primary" id="tryReading">本机复算整张表</button> <button id="restoreReading">恢复原值</button>
<output id="after"></output>
<small>上面展示历史模型答复。本区重放上方错例并使用相同量具时窗，调用与追溯页相同的程序。改变模拟测点后不会调用模型，也不覆盖已记录的答复。</small></article>
<details><summary>按异常原因查漏追及误追</summary><div id="why" class="scroll"></div></details>
<details><summary>完整清单试运行中，哪些回答被截断？</summary><p id="gaugeIntro"></p><div id="meter" class="scroll"></div><p class="fine">按批号与件号组合去重，未给出可解析清单时按空清单统计遗漏。独立十进制脚本和工作台都读取完整表。工作台还留存工件与岗位的变更记录。</p>
<div id="measure"></div></details></section>
<section id="tool"><h2>用自己的脱敏材料试查原件</h2><p>无需账号。可在本机换入最多 50,000 份记录。当前工具只匹配来源，不给新材料套用历史模型意见。重复编号、同序并列或字段不完整都会被标出。</p><details><summary>输入格式与模板</summary>
<p>JSON 包含 asks 和 rows。每条查询依次填写批号、工位、件号、修订号。每份原件按顺序填写编号、批号、工位、件号、修订号、登记序整数和原文。粘贴前移除人员及商业敏感信息。</p>
<button id="sample">填入 2,496 份模拟原件</button> <button id="tie">给第一张工单增加同序原件</button></details>
<textarea id="packet" aria-label="脱敏数据"></textarea>
<div class="row"><button class="primary" id="match">本机定位</button><button id="download" disabled>导出定位明细</button></div><output id="answer"></output></section>
<section><h2>和已经在用的系统如何分工？</h2><p>已有检验模板、质量警报或不合格处置流程时，先验证导出的表能否准确映射。试用阶段保留正式系统的工单状态和审批权限，比较原件追溯、改派复核和交接成本。</p>
<p><a href="https://github.com/weilailaihe/workorder-qc/blob/main/v23/market.md">查看三家厂商文档及试用清单</a>　<a href="inspect.html#cost">已有成熟脚本，值得买吗？</a></p><p class="fine">没有对第三方商业软件进行性能测试。尚无企业试用或实际节时证明。</p></section>
<footer>网关回执末六位偶有重复。查询原始记录时请用请求编号，结合实验类型、组号、输入规模和处理方式核对。<br>补充实验复用了已公开工单，不构成新的独立盲测。<a href="https://github.com/weilailaihe/workorder-qc/blob/main/v23/additional-protocol.md">实验范围</a>　<a href="https://github.com/weilailaihe/workorder-qc/tree/main/v23/evidence">查看明细与复算文件</a></footer></main>
<script>/*INDEX*/</script><script>/*DATA*/</script><script>/*SCRIPT*/</script></body></html>