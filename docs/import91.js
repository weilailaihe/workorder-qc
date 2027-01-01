'use strict';
function mount91(){
 const ids=['part','serial','batch','drawing','root'],names=['工件型号','工件号','批号','当前图纸版次','首检原件编号'];
 let records,loading=false;
 $('rows').parentElement.insertAdjacentHTML('beforebegin','<details><summary>独立核算英寸表 · 保留四位小数</summary>下载 <a href="pins92.csv" download>钢销样表</a>，或导入同表头 CSV。英寸不写入毫米工单。<input type="file" id="inch92" accept=".csv"><div id="result92"></div></details>');
 $('inch92').onchange=async function(){
  const f=this.files[0],dest=$('result92');dest.textContent='';
  if(!f)return;
  try{
   if(f.size>180000)throw Error('文件过大');
   const a=await api('inches',{csv:await f.text()});
   dest.innerHTML='<p>共 '+a.items.length+' 点，越限 '+a.items.filter(x=>x.status==='越限').length+'，触限 '+a.items.filter(x=>x.status==='触限').length+'</p>'+table(['点号','实测 in','余量 μm','判断'],a.items.map(i=>tr([i.point,i.source[2],(i.marginNm/1000).toFixed(2),i.status],i.risk)));
  }catch(e){dest.textContent=e.message}
 };
 $('rows').parentElement.insertAdjacentHTML('beforebegin','<details><summary>量具与图纸核对 · 本机导入</summary><p>1 至 12 行，单位 mm。导入独立记录后可与手录、照片或本机 OCR 的首检值交叉核对。<a href="gauge91.csv" download>下载 CSV 样表</a></p><input type="file" id="met91" accept=".xlsx,.csv,.json"><p id="status91"></p>'+ids.map((k,i)=>field('m91'+k,names[i])).join('')+'<p>按原始编号填写来源链，多个编号用逗号隔开。两份资料若源于同一记录，需重新采集。</p>'+field('sheet92','首检最初来源及转存编号')+field('meter92','量具最初来源及转存编号')+field('drawing92','受控图纸文件编号')+'<label>计量来源<select id="capture92"><option value="unknown">待核实</option><option value="direct">量具直接采集</option><option value="copy">转抄件</option></select></label><label><input id="cert91" type="checkbox"> 已核对量具原件、测点顺序及生效图纸，确认来源独立</label><button id="clear91" type="button">解除附加核对</button></details>');
 mountSheet16(()=>loading?null:records);
 $('clear91').onclick=()=>{if(!loading){$('met91').value='';records=null;$('cert91').checked=false;$('status91').textContent='已解除，常规手工流程不含跨源核验'}};
 $('met91').onchange=async function(){
  records=null;$('cert91').checked=false;
  for(let k of ['sheet92','meter92','drawing92'])$(k).value='';
  $('capture92').value='unknown';
  const f=this.files[0];if(!f)return;
  loading=true;this.disabled=true;$('status91').textContent='导入中…';
  try{
   if(f.size>350000)throw Error('文件超过 350 KB');
   const bytes=new Uint8Array(await f.arrayBuffer());
   let bin='';for(const v of bytes)bin+=String.fromCharCode(v);
   records=(await api('import91',{format:f.name.split('.').pop().toLowerCase(),file:btoa(bin)})).records;
   $('status91').textContent=records.map(r=>[r.part,r.serial,r.batch,r.drawing,r.point,r.gauge,r.measured+' mm',r.at,r.root].join(' · ')).join(' / ');
  }catch(e){$('status91').textContent=e.message}finally{loading=false;this.disabled=false}
 };
 if($('raw'))$('raw').insertAdjacentHTML('afterend','<label><input id="auto91" checked type="checkbox"> 千问首读，遇风险追加 DeepSeek 并要求独立记录</label><label><input id="low91" type="checkbox"> 原图可读性存疑</label><label><input id="critical91" type="checkbox"> 含关键测点</label>'+field('band91','预警带 μm','2','number'));
 return live=>{
  let p={};
  if(live&&$('auto91')?.checked)p={auto91:true,critical91:$('critical91').checked,low91:$('low91').checked,band91:Number($('band91').value)};
  if(loading||($('met91').files.length&&!records))throw Error('请先完成导入');
  if(!records)return p;
  if(!$('cert91').checked)throw Error('请核对独立来源及图纸');
  const split=id=>$(id).value.split(/[,，]/).map(v=>v.trim());
  const lineage={sheet:split('sheet92'),meter:split('meter92'),drawingRef:$('drawing92').value.trim(),capture:$('capture92').value};
  if(lineage.capture!=='direct'||[...lineage.sheet,...lineage.meter,lineage.drawingRef].includes(''))throw Error('请补齐来源链并核对量具直接采集记录');
  const proof91={records,checked:true,lineage};
  for(let k of ids){proof91[k]=$('m91'+k).value.trim();if(!proof91[k])throw Error('请补齐首检原件信息')}
  return {...p,proof91}
 }
}
