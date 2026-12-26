[hidden]{display:none!important}textarea{font:15px/1.6 monospace;width:100%;height:142px;padding:12px;border:1px solid #b5bac3;white-space:pre}h1{font-weight:700}h3{margin:12px 0 6px}p.hint, .note{padding:12px 16px;border-left:3px solid #b41226;background:#faf4f2;margin:14px 0}.steps{display:flex;gap:15px;flex-wrap:wrap;font-size:14px;color:#606872}.steps b{border-bottom:2px solid}summary{cursor:pointer;color:#a51624}code{font-size:15px}#chart{max-height:420px;overflow:auto}.zero{background:linear-gradient(to right,#eee 49.7%,#aaa 49.7%,#aaa 50.3%,#eee 50.3%);height:10px;position:relative;min-width:80px}.zero i{position:absolute;height:100%;background:#295e64}.zero .neg{background:#ae1827}.metrics{display:flex;gap:20px;flex-wrap:wrap;padding-bottom:8px}.metrics div{flex:1;min-width:125px}.metrics b{display:block;font-size:24px}#sign{display:none}.actions{display:flex;flex-wrap:wrap;gap:12px}button:hover{border-color:#ae1827}footer{margin-bottom:32px}.start{padding-bottom:8px}.start h2{margin-bottom:6px}#auditRows{white-space:pre-wrap;line-height:1.9}#stamp{overflow-wrap:anywhere}
@media print{header,footer,.actions,details,#chart,#hidePrint,.steps,button{display:none!important}#sign{display:block;margin:24px 0}body{background:white;border:none;font-size:14px}main{margin:0;padding:0}section{border:none;margin:0;padding:4px}h1{font-size:24px}.metrics b{font-size:20px}}
</style><main><header><b>工单智检　 /　 厂内试用</b><small>断网可用　·　无账户　·　无生产放行权限</small></header>
<h1>尺寸表核对，能省多少时间？</h1>
<div id=setup>
<p>一台电脑、一份脱敏表，两位检验员轮流核对。原流程保留日常工具，辅助流程自动预填。复核人最后查看错项和每单时间差。</p>
<section class=start><div class=row><h2>先练习一张表</h2><div class=actions><button id=manualDemo>练习手填</button><button id=demo>体验自动预填</button></div></div>
<p><small>两位操作者各练习一次。练习数据只用于熟悉界面，不计时汇总，不提供结果导出。</small></p><output id=demoResult></output></section>
<section><h2>复核人准备厂内试用</h2>
<div class=pair><label>试用范围<select id=size><option value=6>6 对 · 先验证流程可用性</option><option value=30>30 对 · 独立取样的正式对照</option></select></label>
<label>现场日常使用的工具<select id=baseline><option value="">请选择</option><option>纸笔或计算器</option><option>表格软件及既有公式</option><option>现有检验软件</option></select></label></div>
<p class=hint>先定取样范围，再连续取单。6 对与 30 对不能混算。保留日常工具和公式，关闭含答案的历史结果。记录实际额外整理耗时。不碰在产系统，不改变工厂检验规则。</p>
<label>直接粘贴电子表格的五列，或导入一份 UTF-8 CSV<textarea id=src autocomplete=off spellcheck=false placeholder="单号,序号,下限mm,上限mm,实测mm&#10;P01,A01,19.95,20.05,20.04&#10;P01,A02,19.95,20.05,20.06&#10;P02,A01,19.95,20.05,20.02"></textarea></label>
<div class=row><input id=file type=file accept=".csv,.tsv,.txt"><button id=tmpl>下载空表头</button></div>
<p><small>单号依次为 P01 至 P06 或 P30。每单 1 至 500 行，同一规格，序号使用英文字母、数字、下划线或短横线。支持逗号或制表符分隔、非负数、至多六位小数。不含个人、客户、产品名称或图纸。</small></p>
<label><input type=checkbox id=permit> 已获厂方及参与人同意，已按连续样本脱敏，并由独立复核人监督。使用模拟数据请选上方练习。</label>
<button id=load class=primary>检查表格并锁定顺序</button><output id=err></output>
</section>
<details><summary>复核已有记录或继续未完成的试用</summary><p>选择原始脱敏表和对应的厂内记录。中断恢复将留下标记。结果摘要无法用于恢复。</p><input id=restore type=file accept=".json"><button id=resume>读取记录</button><output id=resErr></output></details>
</div>
<section id=ready hidden><h2 id=stage></h2><progress id=bar max=12 value=0></progress><p id=summary></p><p id=pass class=hint></p>
<div class=actions><button id=go class=primary>显示本单并计时</button><button id=checkpoint>保存厂内进度</button></div>
<small>请勿关闭页面。两人独立操作，交接前关闭使用过的表格，不能传递答案。计时包含读表、使用常用工具、修正和填写时间。</small></section>
WORK_HERE
<section id=review hidden><h2>请交由独立复核人完成</h2><p>对照原始记录核查下列处置建议与答案，记录任何中断或不适用情形。这里隐藏了人员、方式和耗时，两份提交按随机顺序展示。</p>
<details open><summary>展开源表与两份提交</summary><small>依次为测点数、超差数、边界数、最大超差点、超出量、处置建议。</small><div class=scroll id=auditRows></div></details>
<label>辅助流程比原流程额外花费的准备和收尾人工秒数<input id=cost type=number min=0 max=86400 step=1 placeholder="现场另行计时，确实没有额外操作填 0"></label>
<label>复核情况<select id=quality><option value="">请选择</option><option>已逐单核对，流程可比</option><option>中断或工具差异影响可比性</option><option>判据与现场不一致或存在争议</option></select></label>
<label><input type=checkbox id=witness> 我是独立于两名操作者的复核人，已根据原表核对全部提交，确认记录包含返工和慢单。</label>
<button id=finish class=primary>生成厂内对照报告</button> <button id=backup>保存待复核记录</button><output id=rerr></output></section>
<section id=result hidden><h2 id=heading></h2><p id=scope></p><div class=metrics id=metrics></div><p class=hint id=conclusion></p><p id=qualityLine></p><p id=detail></p><small id=hidePrint>逐单差值为原流程减辅助用时。向左表示辅助较慢，向右表示辅助较快。准备和收尾仅在合计中扣除一次。</small>
<div id=chart><table><thead><tr><th>单号</th><th>原流程秒</th><th>辅助秒</th><th>差值秒</th><th>较慢　｜　较快</th><th>原错项 / 辅助错项</th></tr></thead><tbody id=pairs></tbody></table></div>
<p id=stamp></p><p>限本次尺寸核对任务，含等待，不代表完整工单、全年节省或模型效果。软件无法自行认证企业与人员身份。对外使用前需厂方核验原件并书面同意。</p>
<div id=sign>企业或厂内存档编号 __________________　日期 ____________<br><br>操作者 A __________　操作者 B __________　复核人 __________<br><br>原表及记录已存档 □　允许匿名披露汇总 □　限内部使用 □<br><br>厂方授权代表 __________________　核实方式 __________________</div>
<div class=actions><button id=raw>保存厂内明细</button><button id=brief>导出匿名摘要</button><button id=print class=primary>打印签认单</button></div><small>明细含提交答案及时间戳，须留在厂内。匿名摘要不含原表、编号、日期、人员和逐单明细。</small></section>
<footer>本页仅处理尺寸表，不联网、不调用云端模型。计时为任务经过时间，含操作与等待。现场记录须由厂方保管。</footer></main>
<script>
BASE_HERE
SCRIPT_HERE
</script></html>
