'use strict';
function readInches92(csv){
 const lines=csv.replace(/^\uFEFF/,'').trim().split(/\r?\n/);
 if(lines.shift()!=='point,min_in,max_in,act_in'||!lines.length||lines.length>2000)throw Error('表头或行数不符');
 const ids=new Set();
 return lines.map(line=>{
  const [point,...xs]=line.split(',');
  if(!/^[A-Za-z0-9_.-]{1,35}$/.test(point)||ids.has(point)||xs.length!==3)throw Error('点号无效或重复');
  ids.add(point);
  const [lo,hi,x]=xs.map(v=>{
   if(!/^\d{1,3}(\.\d{1,4})?$/.test(v))throw Error('请用最多四位小数的英寸值');
   const [a,b='']=v.split('.');
   return (Number(a)*10000+Number(b.padEnd(4,'0')))*2540;
  });
  if(lo<=0||lo>=hi||x<=0)throw Error('读数须为正，且上下限次序正确');
  const margin=Math.min(x-lo,hi-x);
  return {point,source:xs,margin,status:margin<0?'越限':margin===0?'触限':'限内'}
 })
}
async function data92(){
 let r=await fetch('pins92.csv');if(!r.ok)throw Error('未读取到钢销数据');return readInches92(await r.text())
}
async function bench92(){
 top91('三台机床的 180 根钢销，有多少要复核？','NIST / SEMATECH 公开案例　·　0.125 ± 0.003 英寸　·　保留四位小数，用整数纳米比较。');
 const area=document.createElement('div');main.append(area);
 try{
 const rows=await data92(),pack=await (await fetch('pins92.json')).json();
 if(!area.isConnected)return;
 const tally=pack.groups.map(x=>[x.machine+' 号',x.counts['限内']||0,x.counts['触限']||0,x.counts['越限']||0]);
 area.innerHTML='<div class="grid"><article><h2>实测值与原始公差</h2>'+table('机床|限内|触限|越限',[...tally,['合计',156,4,20]],3)+'<p>原始文件记录机床、天数、班次和样本序号。20 根越限，另有 4 根恰好触限。45 张表是用这些数据重新排版的图片，全部读对。没有现场拍摄条件下的准确率结论。</p><div class="row"><a href="https://www.itl.nist.gov/div898/handbook/ppc/section5/ppc521.htm">NIST 案例 ↗</a><a href="pins92.csv" download>下载 180 点</a><a href="study92.html">体验钢销录入与复核 →</a></div><details><summary>查看重绘图与 OCR 原始读值</summary><img src="pin92-16.jpg" alt="钢销直径重绘表"><a href="pins92.json">查看所有结果</a></details></article><article><h2>改变分组，二读比例也会变</h2><div class="row"><label>每表点数<select id="size92">'+[1,4,10].map(v=>'<option '+(v===4?'selected':'')+'>'+v+'</option>').join('')+'</select></label><label>预警带 μm<select id="band92">'+[2,5,10,20,30,50].map(v=>'<option>'+v+'</option>').join('')+'</select></label></div><div id="plan92"></div><small>仅推演同一规则在原始测量值上的触发比例。假设首读无误、无缺值且均为普通点。真实结构化文件直接本机复算，不调用云端。历史 150 张表全部触发二读，暂无实际节费证据。</small></article></div><div class="grid"><article><h2>逐点复核　<small>单位为英寸</small></h2><div class="row"><input id="csv92" type="file" accept=".csv"><button id="orig92">恢复原表</button></div><p id="summary92"></p><div style="max-height:310px;overflow:auto" id="detail92"></div><p><small>首列为测点号，后三列为下限、上限及实测英寸值。仅在本地计算，未接入毫米工单。</small></p></article><article><h2>新措辞能否被发现？</h2><p>取 8 份公开汽车召回公告的短语和主题，改成 48 条内部测试。假定手头只有首检表，检查报告中未经证实的归因和处置陈述。</p>'+table('规则|识别风险 / 24|误报 / 24',[['v9.1','4','0'],['v9.2 首轮','19','0'],['同题修订回放','24','0']])+'<p>其中 5 条首轮漏标，含紧固、涂胶和因果陈述。题目由项目方改写和判分，不能代表外部独立盲测。</p><a href="claims92.json">原始出处</a>　<a href="claimResults92.json">逐条判定</a></article></div>';
 const summary=[0,1,2].map(m=>{
  const x=rows.slice(60*m,60*m+60).map(a=>Number(a.source[2]));
  const mean=x.reduce((a,b)=>a+b)/x.length,sd=Math.sqrt(x.reduce((sum,v)=>sum+(v-mean)**2,0)/(x.length-1));
  return {machine:m+1,meanIn:mean.toFixed(6),biasUm:(25400*(mean-.125)).toFixed(2),sdUm:(25400*sd).toFixed(2)}
 });
 const offset=[...summary].sort((x,y)=>Math.abs(y.biasUm)-Math.abs(x.biasUm))[0].machine;
 const variation=[...summary].sort((x,y)=>y.sdUm-x.sdUm)[0].machine;
 area.firstElementChild.insertAdjacentHTML('afterend','<article style="margin-top:18px"><h2>同样有 10 根越限，为什么要查不同的地方？</h2><div class="grid"><div>'+table('机床|均值 in|偏离目标 μm|样本标准差 μm',summary.map(r=>[r.machine+' 号',r.meanIn,r.biasUm,r.sdUm]))+'<small>按 NIST 原始 180 点复算，下面的自选 CSV 不改变本案例。</small></div><div><b>'+offset+' 号机整体偏小，先核对设定。'+variation+' 号机波动最大，先查稳定性。</b><p>先比均值离目标有多远，再比同一台机床的波动。对照标准件、班次和维修记录后才能判断原因。</p><details><summary>对照 NIST 原案例调查</summary>原案例访谈发现 2 号机设定不当，3 号机曾多次停机维修。这些事实来自公开调查，不能只靠尺寸推断。 <a href="https://www.itl.nist.gov/div898/handbook/ppc/section5/ppc525.htm">原案例结论 ↗</a></details><button id="export92">导出三台机床对照</button></div></div></article>');
 $('export92').onclick=()=>save('pin-machines92',{source:pack.source,unit:'inch',target:0.125,summary,offset,variation,note:'均值和波动仅用于选择排查方向'});
 const update=()=>{
  let width=+$('size92').value,band=+$('band92').value,n=0;
  for(let i=0;i<rows.length;i+=width)if(rows.slice(i,i+width).some(a=>a.margin<=band*1000))n++;
  const total=rows.length/width;
  $('plan92').innerHTML='<div class="hint"><strong class="big">'+n+' / '+total+' 组</strong><br>至少一个点进入预警带或超出限值。</div><div class="meter"><div style="width:'+100*n/total+'%"></div></div><p>相对逐表双读，可少发 '+(total-n)+' 次二读请求。按每张首次、二次各请求一次计，总请求从 '+total*2+' 次变为 '+(total+n)+' 次。</p>';
 };
 function show(data){
  $('summary92').textContent=data.length+' 个测点，越限 '+data.filter(x=>x.margin<0).length+'，触限 '+data.filter(x=>!x.margin).length+'。余量为负表示越限。';
  $('detail92').innerHTML=table('点号|下限|上限|实测|余量 μm|结果',data.map(a=>[a.point,...a.source,(a.margin/1000).toFixed(2),a.status]))
 }
 $('size92').onchange=$('band92').onchange=update;update();show(rows);
 $('orig92').onclick=()=>{$('csv92').value='';show(rows)};
 $('csv92').onchange=async e=>{const f=e.target.files[0];if(!f)return;
  try{if(f.size>180000)throw Error('文件过大');show(readInches92(await f.text()))}catch(err){$('detail92').textContent='';$('summary92').textContent=err.message}
 }
 }catch(e){if(area.isConnected)area.textContent='数据未载入，请打开线上演示或启动本地服务。'+e.message}
}
