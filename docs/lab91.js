'use strict';
const $=id=>document.getElementById(id),main=document.querySelector('section'),nav=document.querySelector('nav');
const tabs=['01　原件核对','02　模型选择','03　测试记录','04　工时验证','05　回本测算','06　公开数据验证','07　报告核对'];
const el=(id,label,v,t='text')=>' <label>'+label+'<input id="'+id+'" type="'+t+'" value="'+v+'"></label>';
const table=(labels,rows,selected=-1)=>'<div class="scroll"><table><thead><tr>'+labels.split('|').map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map((r,j)=>'<tr class="'+(j===selected?'selected':'')+'">'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const buttons=(arr,id,k=0)=>'<div class="tabs">'+arr.map((n,j)=>'<button class="'+(k===j?'on':'')+'" data-'+id+'="'+j+'">'+n+'</button>').join('')+'</div>';
function save(name,data){
 let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download=name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
function fieldPlan92(){
 return `<article class="plan92">
 <h2>理想验证方案　<small>工程师整单对照 · 尚未开展</small></h2>
 <p>目前无法安排独立质量工程师参与，因此无法在实际工作流程中完成对照和独立验收。工单智检相对 Excel 能节省多少工时，仍待验证。</p>
 <details><summary>如何排除少抄数字带来的影响？</summary>
 <p>让同一位工程师按随机顺序处理三张难度相近、从未见过的脱敏工单。各组均可复制、粘贴和导入数据，享有相同的原件与历史库访问权限，采用统一验收标准。</p>
 <ol><li>常规人工组使用日常检索工具和报告模板。</li><li>Excel 组增加公式、批量导入和固定规则校验。</li><li>工单智检组可使用上述工具，再用系统核对证据、检索案例、生成 8D 草稿，最终由人签认。</li></ol>
 <p>独立复核者在不知道工具分组的情况下，先检查漏检、错判、无依据归因和退回。再比较质量达标工单从接收到签认的用时，单列抄录、模型等待、补证和返工。</p>
 <p>重点比较工单智检与 Excel。另用相同格式、已校对的数据排除重复录入，观察两组在核对证据和修改报告上是否仍有差异。</p>
 </details></article>`
}
function um(s){if(!/^\d{1,3}(\.\d{1,3})?$/.test(s)||+s<=0)throw Error('毫米值须为正数，最多三位小数');return Math.round(+s*1000)}
function mm(n){return (n/1000).toFixed(3)}
function top91(t,s){main.innerHTML='<h1>'+t+'</h1><div class="sub">'+s+'</div>'}
const demo=['共同错读','单点越限','旧版图纸','常规首检'];
function check91(k=0){
 top91('如果两个 AI 同时抄错，谁能发现？','YC-009　/　这里模拟共同错读。主站历史回执中，两次均读对 20.004，却算错了与下限的关系。');
 const x=['20.014','20.004','20.025','20.025'][k],g=k<2?'20.004':'20.025';
 main.innerHTML+=buttons(demo,'case',k)+'<div class="grid"><article><h2>01　核对三份记录 <small>　M01　/　mm</small></h2><div class="fields">'+el('q','千问读值',x)+el('d','DeepSeek 读值',x)+el('g','量具 G7 原值',g)+el('l','表内下限','20.005')+el('h','表内上限','20.045')+el('rev','表内图号',k===2?'V2':'V3')+'</div><p id="spec"></p><label><input id="copy92" type="checkbox"> 两份记录来自同一原件，或量具值为转抄</label><details><summary>编辑图纸与来源</summary><div class="fields">'+el('part','工件型号','B20')+el('sn','工件号','S9001')+el('batch','批号','B16')+el('root','原表来源','FORM-1')+el('official','有效图号','V3')+el('eff','生效日期','2026-09-01','date')+el('n','公称值','20.025')+el('minus','下偏差绝对值','0.020')+el('plus','上偏差绝对值','0.020')+'</div></details><div id="drop">拖入一行量具记录　<a download href="gauge91.csv">下载样表</a><input type="file" id="file" accept=".csv,.json"><small id="src"></small></div></article><article><h2>02　独立复算 <small>　整数微米</small></h2><div id="out" aria-live="polite"></div><div class="row"><button class="hot" id="export">导出核验单</button><button id="reset">重置</button><a href="desk7.html#case">进入工单 →</a></div></article></div>';
 let record={part:'B20',serial:'S9001',batch:'B16',drawing:'V3',effective:'2026-09-01',point:'M01',nominal:'20.025',minus:'0.020',plus:'0.020',critical:'1',gauge:'G7',measured:g,at:'2026-12-12T11:30:00+08:00',root:'G7-1'},imported=false,report,invalid=false;
 function compute(){
  report=null;$('export').disabled=true;
  try{
   const f=Object.fromEntries([...main.querySelectorAll('input:not([type=file])')].map(i=>[i.id,i.value.trim()]));
   if(Object.values(f).includes(''))throw Error('缺少记录，禁止交接');
   let [q,d,z,l,h,n,a,b]=['q','d','g','l','h','n','minus','plus'].map(i=>um(f[i]));
   const lo=n-a,hi=n+b;
   if(l>=h||lo<=0)throw Error('请核对图纸与表内区间');
   const problems=[];
   if(f.part!==record.part||f.sn!==record.serial||f.batch!==record.batch)problems.push('工件或批次不一致');
   if(f.rev!==f.official||record.drawing!==f.official||record.effective!==f.eff||record.at.slice(0,10)<f.eff)problems.push('图纸版本或生效时间不同');
   const norm=v=>v.normalize('NFKC').toLowerCase().replace(/[ ._-]/g,'');
   if($('copy92').checked||norm(f.root)===norm(record.root))problems.push('两份记录同源');
   if(l!==lo||h!==hi||n!==um(record.nominal)||a!==um(record.minus)||b!==um(record.plus))problems.push('图纸参数与表单不符');
   if(q!==d)problems.push('两次读值不同');
   if(z!==q||z!==d)problems.push('读值与量具相差 '+Math.max(Math.abs(q-z),Math.abs(d-z))+' μm');
   const deviation=z<lo?lo-z:z>hi?z-hi:0;
   const status=v=>v<lo?'低于下限':v>hi?'高于上限':v===lo||v===hi?'触限':'限内';
   const action=problems.length?'暂停交接':deviation?'隔离待查':status(z)==='触限'?'边界复核':'待人工确认';
   $('spec').textContent='图纸 '+f.official+'　'+mm(lo)+' ～ '+mm(hi)+' mm　·　'+f.sn+' / '+f.batch;
   $('src').textContent=(imported?'本地导入':'模拟录入')+' · '+record.gauge+' / '+record.root+' · '+record.at.slice(0,10);
   if(invalid)throw Error('导入失败。请核对样表字段与格式，或重置。');
   $('out').innerHTML=table('来源|微米|按生效图纸',['千问','DeepSeek','量具原件'].map((t,j)=>[t,[q,d,z][j],status([q,d,z][j])]),2)+'<div class="hint '+(!problems.length&&!deviation?'ok':'')+'"><strong class="big">'+action+'</strong><br>'+(problems.join('，')||'记录一致，仍需复核')+'。'+(deviation?'量具越限 '+deviation+' μm。':'')+'</div><p>若表单和量具都抄自同一份错误记录，系统可能无法发现。关键尺寸须核对原件或独立复测。</p>';
   report={commonSource:$('copy92').checked,type:'模拟核验，不能放行',form:f,record:{...record,measured:f.g},imported,problems,lo,hi,deviation,action,time:new Date().toISOString()};$('export').disabled=false
  }catch(e){$('out').textContent='暂停 · '+e.message}
 }
 async function file(f){
  if(!f)return;invalid=true;compute();
  try{
   if(f.size>12000)throw Error();
   const t=(await f.text()).trim(),lines=t.split(/\r?\n/),keys=Object.keys(record);
   const rows=f.name.toLowerCase().endsWith('.json')?JSON.parse(t):lines.length===2&&lines[0]===keys.join(',')&&lines[1].split(',').length===keys.length?[Object.fromEntries(lines[1].split(',').map((v,i)=>[keys[i],v]))]:[];
   const r=rows[0];
   if(!Array.isArray(rows)||rows.length!==1||Object.keys(r).length!==keys.length||keys.some(j=>typeof r[j]!=='string'||!r[j].trim())||r.point!=='M01'||!['0','1'].includes(r.critical)||!/^\d{4}-\d\d-\d\dT.*(Z|[+-]\d\d:\d\d)$/.test(r.at)||isNaN(Date.parse(r.at)))throw Error();
   for(let key of ['measured','nominal','minus','plus'])um(r[key]);
   record=r;imported=true;$('g').value=r.measured;$('g').readOnly=true;invalid=false;
  }catch{}compute()
 }
 for(let b of main.querySelectorAll('[data-case]'))b.onclick=()=>check91(+b.dataset.case);
 $('drop').ondragover=e=>{e.preventDefault();$('drop').className='over'};$('drop').ondragleave=()=>$('drop').className='';
 $('drop').ondrop=e=>{e.preventDefault();$('drop').className='';file(e.dataTransfer.files[0])};$('file').onchange=e=>file(e.target.files[0]);
 $('reset').onclick=()=>check91(k);$('export').onclick=()=>report&&save('YC-009',report);
 for(let i of main.querySelectorAll('input:not([type=file])'))i.oninput=compute;compute()
}
function route91(j=0){
 top91('哪一单值得多读一次？','选取输入条件，查看处理路径。下方按历史模型单价折算，仅含读表，不含审核、人工或部署。');
 main.innerHTML+=buttons(['量具导出','清晰标准表','普通照片','关键尺寸','低清照片','靠近限值'],'route',j)+'<div class="grid"><article><h2>125 张模拟首检表　/　1,000 个测点</h2>'+table('方法|有数判对|缺值|元 / 张',[['千问单读复算',928,72,'0.00145'],['DeepSeek 单读复算',928,72,'0.00268'],['双读复算',928,72,'0.00413'],['深度思考直算',928,72,'0.01138']],j<2?-1:j===2?0:2)+'<p>125 张表共 375 次历史调用。深度思考正确识别了 72 处缺值，仍需补测。四组均检出 331 处越限。常规模型直接判断时，共同漏判 16 处。千问单读复算比深度思考少花 87.2% 模型费。</p><a href="compare9.html">查看原始模型对照 →</a></article><article><h2>本单建议</h2><div class="hint"><b class="big">'+['本地解析','本机 OCR','千问首读','追加二读','追加二读','追加二读'][j]+'</b><br>'+['CSV、Excel 或 JSON 直接核对','限定四行框表，识别存疑则暂停','假定完整、非关键且远离边界','关键尺寸须另核量具记录','图像有疑问，保留原件并补拍','预警带默认 2 μm，可按工序设置'][j]+'。读表约 ¥'+(j<2?'0':j===2?'0.00145':j===4?'0.00327':'0.00413')+' / 张。</div><p>低清 200 点中，千问误报 1 点、待核 18 点，双读误报 0 点、待核 20 点。DeepSeek 单读误报 0 点、待核 17 点。</p><p>本批 150 张历史表全部触发二读，未验证动态路由能降低总费用。</p></article></div>';
 for(let b of main.querySelectorAll('[data-route]'))b.onclick=()=>route91(+b.dataset.route)
}

function results91(k=0){
 top91('先封存答案，再逐项核对','内部合成测试　/　550 个跨源用例、200 张新图、300 份 8D 文本。各自单独统计。');
 const names=['透视偏转','明暗反光','模糊压缩','字体列序','复杂背景','红黑划改','遮挡缺失','清晰对照'];
 main.innerHTML+='<div class="grid"><article><h2>图片整表读对　/　共 200 张</h2>'+table('场景|张数|首轮正确|回放正确|回放待核',names.map((n,i)=>[n,i<4?30:20,[30,24,15,28,0,0,0,20][i],[30,27,25,28,19,0,0,20][i],[0,3,5,2,1,20,20,0][i]]),k)+'<p>首轮 117 张正确，83 张暂停。修正后同批 149 张正确，51 张暂停。两轮均未观察到错误读值通过。</p></article><article><div class="row"><select id="pick">'+names.map((n,i)=>'<option '+(k===i?'selected':'')+'>'+n+'</option>').join('')+'</select><a download href="hold91-'+k+'.jpg">下载原图</a></div><img alt="模拟表样例" src="hold91-'+k+'.jpg"><p><b>跨源核查</b>　450 个冲突被拦截，100 个对照通过核对。未覆盖量具与原表同时出错。</p><p><b>8D 逐行标记</b>　原规则 188 份、首轮 286 份、修订后同题 300 份完全匹配。首轮漏标含「换版完成」的复合陈述。</p><p>另测 50 张新图，38 张正确、12 张待核。100 份新稿首轮匹配 80 份，另 20 份漏标，仍须人工审核。</p><a href="fresh91.json">新题记录</a>　<a href="tests91.json">首轮明细</a>　<a href="replay91.json">回放明细</a>　<a href="evidence91.json">冲突记录</a></article></div>';
 $('pick').onchange=e=>results91(e.target.selectedIndex)
}
function roi91(){
 top91('每单至少省下多久，工位才能回本？','以下数值均为情景假设。工程师整单对照尚未开展，不能用抄录练习的时间差估算收益。');
 const fields=[['采用量 / 月',210],['时薪 / 元',60],['假设整单省时 / 秒',180],['月费 / 元',300],['部署 / 元',3000],['摊销月数',12],['培训 / 元',0],['设备 / 元',0],['月维护 / 元',0],['模型费 / 单',0.015],['转人工率 %',0],['每次补证 / 秒',90],['误报率 %',0],['每次复核 / 秒',60],['平均返工 / 秒',0]];
 main.innerHTML+='<div class="grid"><article><h2>一个工位的成本假设</h2><div class="fields">'+fields.map(([l,x],i)=>el('v'+i,l,x,'number')).join('')+'</div><div class="row"><button id="high">试算 30% 转人工</button><button id="base">恢复基础假设</button></div></article><article id="balance"></article></div>';
 function update(){
  let a=fields.map((_,i)=>$('v'+i).valueAsNumber),[n,w,s,r,d,m,t,e,u,c,h,p,f,y,z]=a;
  if(a.some(v=>!Number.isFinite(v)||v<0)||!n||!w||!m||h>100||f>100||![m,n].every(Number.isInteger)){$('balance').textContent='采用量、摊销月数须为正整数，时薪须为正数，比例不能超过 100%。';return}
  let fixed=r+u+(d+t+e)/m,cost=fixed+c*n,need=cost*3600/w/n,net=s-h*p/100-f*y/100-z,gain=net*w/3600-c,room=s-f*y/100-z-need;
  $('balance').innerHTML='<h2>试算月结余　/　元</h2><strong class="big">'+(gain*n-fixed).toFixed(2)+'</strong><div class="hint">每单需净省 <b>'+need.toFixed(2)+' 秒</b>，假设净省 '+net.toFixed(1)+' 秒。</div>'+table('指标|计算结果',[['每月总成本',cost.toFixed(2)+' 元'],['回本最低单量',gain>0?Math.ceil(fixed/gain)+' 单':'无法覆盖变动成本'],['转人工率上限',room<0?'零转人工仍不足':(p?Math.min(100,100*room/p):100).toFixed(1)+'%']])+'<p>净省时扣除补证、误报复核和返工。各项须分开计时，避免重复。这里只计人工时间价值，尚无企业收益实测。</p><a href="#4">查看工时验证方案 →</a>';
 }
 for(let i of main.querySelectorAll('input'))i.oninput=update;
 $('high').onclick=()=>{$('v10').value=30;update()};$('base').onclick=roi91;update()
}
function start91(){
 nav.innerHTML=tabs.map((s,j)=>'<button data-page="'+j+'">'+s+'</button>').join('');
 function go(){
  let k=/^#[1-7]$/.test(location.hash)?Number(location.hash[1])-1:0;
  for(let b of nav.children){b.classList.toggle('on',+b.dataset.page===k);b.onclick=()=>location.hash=+b.dataset.page+1}
  $('err').textContent='';[check91,route91,results91,pair91,roi91,bench92,report93][k]();window.scrollTo(0,0)
 }
 window.onhashchange=go;go()
}
