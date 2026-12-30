'use strict';
function mount91(){
 const ids=['part','serial','batch','drawing','root'],names=['工件型号','工件号','批号','当前图纸版次','首检原件编号'];
 let records,loading=false;
 $('rows').parentElement.insertAdjacentHTML('beforebegin','<details><summary>量具与图纸核对 · 本机导入</summary><p>1 至 12 行，单位 mm。导入独立记录后可与手录、照片或本机 OCR 的首检值交叉核对。<a href="gauge91.csv" download>下载 CSV 样表</a></p><input type="file" id="met91" accept=".xlsx,.csv,.json"><p id="status91"></p>'+ids.map((k,i)=>field('m91'+k,names[i])).join('')+'<label><input id="cert91" type="checkbox"> 已核对量具原件、测点顺序及生效图纸，确认来源独立</label><button id="clear91" type="button">解除附加核对</button></details>');
 $('clear91').onclick=()=>{if(!loading){$('met91').value='';records=null;$('cert91').checked=false;$('status91').textContent='已解除，常规手工流程不含跨源核验'}};
 $('met91').onchange=async function(){
  records=null;$('cert91').checked=false;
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
  const proof91={records,checked:true};
  for(let k of ids){proof91[k]=$('m91'+k).value.trim();if(!proof91[k])throw Error('请补齐首检原件信息')}
  return {...p,proof91}
 }
}
