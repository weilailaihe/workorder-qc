'use strict';
async function trials(){
 const s=await read('summary72'),el=get('supplement');
 el.innerHTML=`<h2 id="paired">同一批 60 张工单，换五种处理方式</h2><article>
 <p>每张工单同时核对全部读数和偏差、异常行的取证覆盖、8D 八段是否齐全。数字正确不能证明诊断正确。</p>
 <div class="scroll"><table id="totals"></table></div><p>最后两组共用同一条流程。审核前的初稿也接受结构评分。审核会主动中止可疑工单，不能根据通过率推断审核无用或检索有效。</p>
 <details><summary>逐张检查通过和失败</summary><p>编号从 0 开始。每项依次显示数字、取证、结构的结果。✓ 表示通过，× 表示未通过或无完整结果。</p><div class="scroll"><table id="individual"></table></div></details></article>
 <div class="two"><article><h2>第一轮有四张中止</h2><p>56 张完成建单、退回、再审和归档，中位耗时 39.73 秒，含排队。41、50、51 号触发本地断言检查，45 号响应格式无效。41 号的“恢复供电”被误判为“复测恢复”，已调整标题解析。</p>
 <p>脚本模拟检验员、工程师和主管，未计人工工时。主动取消另测 1 张。</p></article>
 <article><h2>主管核查增加了等待</h2><p>另测 30 张新单，21 张首次完成。9 张已建单，主管复核请求等待超过 12 秒。把该环节的客户端超时调至 240 秒后，在原工单续办，9 张均完成。</p><p>脚本在独立数据库执行了两轮模拟复测，主管对草稿的核查意见只供参考。</p></article></div>
 <h2>8D 审核能否经得住换序？</h2><article><p>三套不同措辞、不同读数的程序合成报告，每套 200 份。原序与随机重组均为每批 4 份。整份所有错误段号均须吻合，无回复计失败。</p>
 <div class="scroll"><table id="audits"></table></div>
 <p>各格为「模型首答 → 加规则和有限缺项补查」的匹配份数。首答保留格式错误。先测 A，再修正等值单位换算。B 暴露复验与制度执行漏检，补充执行凭证检查后换 C 验证。三批难度不等。C 组单审有两次网络故障，另行复查后 38/40，两份误报仍保留。</p>
 <details><summary>展开未匹配的段号</summary><div class="scroll"><table id="misses"></table></div></details></article>
 <h2>132 张低置信度样本</h2><article><div class="scroll"><table id="hard"></table></div>
 <p>从旧版取正常与异常混合的线束得分最低 60 张、同时触发低分与分歧条件的钢板 72 张。云端只看到图片及类别说明，未提供标注。和上面的本地评估有重叠。</p></article>
 <article><h2>点击核对模型原始记录</h2><p id="usage"></p><div class="actions"><a class="button hot" download href="records72.json">脱敏输入、输出及用量</a><a download href="summary72.json">下载汇总</a><a href="https://github.com/weilailaihe/workorder-qc/blob/main/docs/acceptance72.md">如何复算</a></div></article>`;
 const names=['单次生成','加程序复算','双模型协作','协作加检索','加独立审核'];
 row(get('totals'),['方案','数字','取证','结构','三项均通过','相较上一行新增 / 失去'],true);
 s.totals.forEach((a,i)=>row(get('totals'),[names[i],...a,i?s.changes[i-1].join(' / '):'—']));
 row(get('individual'),['编号',...names],true);
 s.marks.forEach((a,i)=>row(get('individual'),[i,...a.map(v=>v.slice(0,3).map(x=>x?'✓':'×').join(' '))]).slice(1).forEach((c,j)=>c.className=a[j][3]?'match':'miss'));
 row(get('audits'),['题组','原序 / 200','重排 / 200','单份','换序后段号改变'],true);
 row(get('misses'),['组别','方式','报告','预期','实际'],true);
 const tag=v=>v===null?'缺结果':v.length?v.map(k=>'D'+k).join('、'):'无';
 ['audit','verify','final'].forEach((k,i)=>{
   const a=s[k],set=['A','B','C'][i];
   row(get('audits'),[set,...['n','s','u'].map(z=>a[z].raw+' → '+a[z].hit+(z==='u'?' / '+a[z].n:'')),a.different]);
   for(const z of ['n','s','u'])for(const t of a[z].failed)row(get('misses'),[set,({n:'原序',s:'重排',u:'单份'})[z],t.id,tag(t.gold),tag(t.final)]);
 });
 row(get('hard'),['类别','张数','旧方法','新版本地','千问 Flash'],true);
 for(const [k,title] of [['plate','钢板'],['wire','线束']]){const a=s.photo[k];row(get('hard'),[title,a.n,a.old,a.new,a.cloud])}
 const u=s.usage;
 get('usage').textContent='本次增量有 '+u.attempts+' 次请求收到回执，成功解析 '+u.ok+' 次，合计 '+u.tokens.toLocaleString('zh-CN')+' 个词元。回执按配置单价估算 '+u.estimate.toFixed(4)+' 元，另有 '+s.unconfirmed+' 笔预留无回执。实际以平台结算为准。仅证明 OpenCSG 主站调用，盐城社区认定待核。';
 if(location.hash==='#paired')get('paired').scrollIntoView();
}
trials().catch(()=>get('supplement').textContent='无法加载，请通过本机服务或在线版访问。');
