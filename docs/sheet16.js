'use strict';
function mountSheet16(getRecords) {
 const panel = document.createElement('details');
 panel.id='checkSheet16';
 panel.innerHTML='<summary>原件与抄件逐点核对 · 支持混合单位</summary>'+
 '<p>先在上方导入独立量具记录。可在此粘贴抄件，或用虚构样例试一试。复算以量具原件为准，不会改写工单。</p>'+
 '<p>每行按顺序填写测点、单位、公称值、下偏差、上偏差、实测值。用英文逗号或制表符分列，缺测写 ?。</p>'+
 '<label>抄件 A<textarea rows="3" id="copyA16" placeholder="M01,mm,20.025,-0.020,+0.020,20.004"></textarea></label>'+
 '<label>抄件 B（可选）<textarea rows="2" id="copyB16" placeholder="M01,um,20025,-20,+20,20004"></textarea></label>'+
 '<p>'+btn('compare16','本机核对',true)+' '+btn('example16','模拟两次共同错读')+'</p>'+
 (online?'<fieldset><legend>仅上传脱敏首检表</legend><input type="file" id="image16" accept="image/png,image/jpeg"><label>策略<select id="rule16"><option value="check">临界、关键或冲突时复读</option><option value="dual">两种模型都读</option><option value="single">千问首读</option></select></label><label><input type="checkbox" id="consent16">同意向当前网关发送已脱敏的表格图片，会产生模型费用。量具原件仅供本机比对。</label>'+btn('cloud16','在线读表并核对')+'</fieldset>':'<p>当前为离线模式，图片模型调用关闭。</p>')+
 '<section id="diff16" aria-live="polite"></section>';
 $('rows').parentElement.before(panel);
 const output=$('diff16'), buttons=Array.from(panel.querySelectorAll('button'));
 let revision=0,busy=false;
 function invalidate(){
  revision++; output.replaceChildren();
  if($('consent16'))$('consent16').checked=false;
 }
 for(const id of ['met91','copyA16','copyB16','image16','rule16'])if($(id))$(id).addEventListener('input',invalidate);
 $('clear91').addEventListener('click',invalidate);
 const parse=id=>$(id).value.trim().split(/\r?\n/).map(line=>line.split(/[,\t]/).map(s=>s.trim()));
 const record={part:'B20',serial:'S9001',batch:'B16',drawing:'V3',effective:'2026-09-01',point:'M01',nominal:'20.025',minus:'0.020',plus:'0.020',critical:'1',gauge:'G7',measured:'20.004',at:'2026-12-12T11:30:00+08:00',root:'G7-1'};
 async function run(mode) {
  if(busy)return;
  const sample=mode==='test';
  const turn=++revision;
  busy=true;buttons.forEach(b=>b.disabled=true);
  output.textContent='正在比对原始测点…';
  try{
   const records=sample?[record]:getRecords();
   if(!records)throw Error('请先导入独立量具原件，或选择模拟样例。');
   const payload={mode:'offline',records};
   if(sample)payload.copies=[[['M01','mm','20.025','-0.020','+0.020','20.014']],[['M01','um','20025','-20','+20','20014']]];
   else if(mode==='offline'){
    if(!$('copyA16').value.trim())throw Error('抄件 A 不能为空。');
    payload.copies=[parse('copyA16')]; if($('copyB16').value.trim())payload.copies.push(parse('copyB16'));
   }else{
    const file=$('image16').files[0];
    if(!file||file.size>345000||!$('consent16').checked)throw Error('请选取 345 KB 内的图片并单次确认上传。');
    $('consent16').checked=false;
    payload.mode='assisted';payload.consent=true;payload.policy=$('rule16').value;
    const a=new Uint8Array(await file.arrayBuffer());let s='';for(const byte of a)s+=String.fromCharCode(byte);
    payload.image=btoa(s);
   }
   if(turn!==revision)return;
   const a=await api('sheet16',payload);
   if(turn!==revision||!panel.isConnected)return;
   output.innerHTML='<h3>'+(sample?'模拟 · 两份抄件均为 20.014 mm，原件 20.004 mm':a.reads+' 份抄件与原件比对')+'</h3>'+
    table(['点号','限值 μm','原件 μm','原件判定','需核查','建议'],a.points.map(p=>tr([p.id,p.low+' – '+p.high,p.actual??'缺',({外:'越限',内:'限内',边:'触限',缺:'缺测'})[p.label],(p.common?'两份抄件一致但与原件不符。':'')+p.conflict.join('，')||'无',p.action],!!p.conflict.length||p.label!=='内')))+
    '<p>'+esc(a.evidence)+'</p>'+a.receipts.map(t=>'<p>'+esc(t.model)+' · 回执尾号 '+esc(t.tail)+' · '+esc(t.ms)+' ms</p>').join('');
  }catch(e){if(turn===revision)output.textContent=e.message}
  finally{busy=false;buttons.forEach(b=>b.disabled=false)}
 }
 $('compare16').onclick=()=>run('offline');$('example16').onclick=()=>run('test');if($('cloud16'))$('cloud16').onclick=()=>run('assisted');
}
