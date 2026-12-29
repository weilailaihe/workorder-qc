'use strict';
const $=id=>document.getElementById(id),db='qc-field9',coin=()=>crypto.getRandomValues(new Uint8Array(1))[0]%2;
let data=JSON.parse(localStorage.getItem(db)||'[]'),row=null,started;
const label=()=>row.methods[row.entries.length]+' · '+row.orders[row.entries.length];
const elapsed=()=>Math.round((performance.now()-started)/10)/100;
for(const a of data)if(a.state==='active'){a.state='interrupted';a.reason='页面重新加载'}
function sync(){
 localStorage.setItem(db,JSON.stringify(data));
 const complete=data.filter(a=>a.state==='complete'),both=complete.filter(a=>a.entries.every(e=>e.result==='正确'));
 const diff=both.map(a=>a.entries.reduce((n,e)=>n+(e.mode==='手工'?1:-1)*e.seconds,0)).sort((a,b)=>a-b);
 const mid=diff.length/2,median=mid?(diff[Math.floor(mid)]+diff[Math.ceil(mid)-1])/2:null;
 const all=data.flatMap(x=>x.entries);
 const by=['手工','辅助'].map(m=>{const list=all.filter(v=>v.mode===m);return m+' '+list.length+' 单，漏检 '+list.filter(v=>v.result==='漏检').length+' 单，其他错误 '+list.filter(v=>v.result==='其他错误').length+' 单'});
 $('stats').textContent='完成 '+complete.length+' 组，中止 '+data.filter(a=>a.state==='interrupted').length+' 组。'+by.join('。')+'。'+(mid?'两单均正确的 '+diff.length+' 组，手工减辅助的中位时间差为 '+median.toFixed(2)+' 秒。':'暂无两单均正确的完整配对。');
}
sync();
function reset(){sync();row=null;started=undefined;$('go').hidden=false;$('go').textContent='分配顺序';$('setup').hidden=false;$('stop').hidden=true;$('outcome').hidden=true;$('time').textContent='';$('stage').textContent='开始前登记';$('consent').checked=false;$('pair').value=''}
function advance(){sync();$('go').hidden=false;$('go').textContent='开始计时';$('time').textContent='';$('stage').textContent=label();$('outcome').hidden=true;$('stop').hidden=false}
$('go').onclick=()=>{
 $('message').textContent='';
 if(!row){
  let who=$('who').value.trim(),pair=$('pair').value.trim();
  if(!$('consent').checked||![who,pair].every(v=>/^[a-z0-9]{1,12}$/i.test(v))||data.some(v=>v.who===who&&v.pair===pair)){$('message').textContent='请确认同意、两个代号及配对编号未重复。';return}
  row={who,pair,methods:coin()?['辅助','手工']:['手工','辅助'],orders:coin()?['A','B']:['B','A'],state:'active',entries:[]};
  data.push(row);$('setup').hidden=true;advance();return
 }
 if(started===undefined){started=performance.now();row.start=new Date().toISOString();$('go').textContent='完成复核，停止计时';sync();return}
 row.duration=elapsed();started=undefined;$('time').textContent=row.duration+' 秒';$('go').hidden=true;$('outcome').hidden=false;$('redo').value='';$('result').value='';sync()
};
setInterval(()=>{if(started!==undefined)$('time').textContent=elapsed().toFixed(1)+' 秒'},150);
$('commit').onclick=()=>{
 const redo=Number($('redo').value),result=$('result').value;
 if(!result||!$('redo').value||redo<0||redo>row.duration){$('message').textContent='请选择结果，并填写包含在总时长内的返工秒数。';return}
 $('message').textContent='';
 row.entries.push({mode:row.methods[row.entries.length],sheet:row.orders[row.entries.length],start:row.start,seconds:row.duration,result,redo});delete row.start;delete row.duration;
 if(row.entries.length===2){row.state='complete';reset()}else advance()
};
$('stop').onclick=()=>{row.state='interrupted';if(started!==undefined)row.partial=elapsed();reset()};
$('export').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='field9.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)};
