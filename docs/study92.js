'use strict';
const db92='qc.study92.v1',list92=JSON.parse(localStorage.getItem(db92)||'[]'),coin92=()=>crypto.getRandomValues(new Uint32Array(1))[0]%2;
const store92=()=>localStorage.setItem(db92,JSON.stringify(list92));
const median92=xs=>{const a=[...xs].sort((x,y)=>x-y);return a.length?(a[Math.floor(a.length/2)]+a[Math.ceil(a.length/2)-1])/2:null};
function random92(a){for(let i=a.length-1;i>0;i--){let k=crypto.getRandomValues(new Uint32Array(1))[0]%(i+1);[a[k],a[i]]=[a[i],a[k]]}return a}
let all92,run92,tick92;
function interrupt92(){
 if(!run92)return;
 if(run92.current)run92.current.elapsed=(performance.now()-tick92)/1000;
 run92.state='中止';store92();run92=null
}
window.addEventListener('pagehide',interrupt92);
window.addEventListener('pageshow',e=>{if(e.persisted&&all92)home92()});
function home92(){
 $('err').textContent='';
 for(let v of list92)if(v.state==='进行中')v.state='中止';store92();
 const complete=list92.filter(x=>x.state==='完成'),delta=[];
 for(let t of complete)for(let j=0;j<10;j+=2){
  const pair=t.entries.slice(j,j+2);
  if(pair.every(x=>x.attempts.length===1&&!x.focusLoss))delta.push(pair.reduce((n,x)=>n+x.seconds*(x.mode==='手工'?1:-1),0))
 }
 const both=median92(delta);
 const rows=complete.flatMap(t=>t.entries);
 const first=rows.filter(x=>x.attempts.length===1).length;
 const missing=rows.filter(x=>!x.attempts[0].action).length;
 main.innerHTML=`<h1>录入与复核，哪一步容易遗漏？</h1>
 <p class="sub">本练习直接使用结构化原值。预填同时省去了抄写和部分判断，时间差无法单独归因于 AI，也不能用于估算整单收益。</p>
 <div class="grid"><article><h2>操作说明</h2>
 <p><b>手工</b>　将原表实测值逐行填入右侧空格，保留四位小数和末尾的零，再选择每行判定。</p>
 <p><b>辅助</b>　逐行核对已填的读数和判定。两种方式都要亲自选择本单处置。</p>
 <p>每单开始后计时，含纠错时间。切出页面会留痕，刷新或离开记中止。</p>
 ${el('participant','匿名代号（英文字母或数字，每人首次参加一次）','')}
 <p><label><input type="checkbox" id="consent"> 同意在本机保存匿名答题记录与计时，未预先查看测试答案</label></p>
 <button id="start" class="hot">分配任务</button></article>
 <article><h2>本机练习记录</h2>
 ${table('项目|结果',[
  ['完成 / 中止',complete.length+' / '+(list92.length-complete.length)+' 场'],
  ['首答正确',rows.length?first+' / '+rows.length+' 单':'暂无'],
  ['需要纠错',rows.length-first+' 单'],
  ['其中首答漏选处置',missing+' 单']
 ])}
 <p>按完整场次统计工单。中止记录另存，参与者身份未经核实。</p>
 <button id="export">导出全部匿名记录</button>
 <details><summary>查看操作时间差</summary>
 <p>首答均正确且未切出共 ${delta.length} 对。${both===null?'暂无配对时间差。':'手工减辅助的时间差中位数为 '+both.toFixed(2)+' 秒。'}</p>
 <small>计时仅覆盖四点表的操作，不含图片识别、模型等待、报告修改与签认。</small></details>
 </article></div>${fieldPlan92()}`;
 $('export').onclick=()=>save('pin-study92',list92);
 $('start').onclick=()=>{
  const who=$('participant').value.trim().toUpperCase();
  if(!/^[A-Z0-9]{1,12}$/.test(who)||who==='TEST'||!$('consent').checked||list92.some(v=>v.who===who&&v.state==='完成')){$('err').textContent='请确认同意，填写有效代号，TEST 为保留字';return}
  const design=random92([[16,18],[19,43],[25,41],[20,24],[0,12]]),first=coin92(),orders=[];
  design.forEach(([a,b],i)=>{
   const pair=coin92()?[a,b]:[b,a];
   pair.forEach((sheet,j)=>orders.push({sheet,pair:i+1,mode:(first+i+j)%2?'辅助':'手工'}))
  });
  run92={schema:'pin92-1',who,state:'进行中',started:new Date().toISOString(),orders,entries:[]};list92.push(run92);store92();ready92()
 }
}
function ready92(){
 $('err').textContent='';
 const i=run92.entries.length;
 if(i===10){run92.state='完成';run92.ended=new Date().toISOString();store92();run92=null;home92();return}
 main.innerHTML='<article><h1>第 '+(i+1)+' / 10 单　·　'+run92.orders[i].mode+'</h1><p>低于下限或高于上限为越限，等于任一限值为触限。只要有触限或越限，选择隔离复测。每行都请核对原始读数。</p><button class="hot" id="begin">开始本单</button> <button id="abort">中止</button></article>';
 $('begin').onclick=task92;$('abort').onclick=()=>{interrupt92();home92()}
}
function task92(){
 const {sheet,mode,pair}=run92.orders[run92.entries.length],auto=mode==='辅助',rows=all92.slice(4*sheet,4*sheet+4);
 const rec=run92.current={sheet,mode,pair,focusLoss:0,started:new Date().toISOString(),attempts:[]};
 const choices=['限内','触限','越限'];
 const select=(i,v)=>'<select aria-label="第'+(i+1)+'行判断" id="s'+i+'"><option value="">选择</option>'+choices.map(s=>'<option '+(auto&&s===v?'selected':'')+'>'+s+'</option>').join('')+'</select>';
 const hint=auto?'逐行核对预填的读数和判定。':'照原表逐行填入实测值，保留四位小数，再选判定。例如 0.1200 要保留末尾的零。';
 const heading=auto?'核对预填值':'填入实测值';
 const form=rows.map((r,i)=>[r.point,...r.source,'<input aria-label="第'+(i+1)+'行实测值" inputmode="decimal" style="width:105px" id="x'+i+'" value="'+(auto?r.source[2]:'')+'">',select(i,r.status)]);
 main.innerHTML=`<h1>${mode}核对　·　第 ${run92.entries.length+1} 单</h1>
 <article class="study92"><p>${hint} 实测等于任一限值时选触限。</p>
 ${table('测点|下限|上限|原表实测|'+heading+'（英寸）|判定',form)}
 <p>触限或越限均须隔离复测。核对后，请选择本单处置。</p>
 <div class="row"><label for="action"><b>本单处置（必选）</b></label><select id="action"><option value="">请选择处置</option><option>隔离复测</option><option>常规复核</option></select><button class="hot" id="done">确认本单</button><button id="abort">中止</button></div></article>`;
 store92();tick92=performance.now();
 $('abort').onclick=()=>{interrupt92();home92()};
 $('done').onclick=()=>{
  const elapsed=(performance.now()-tick92)/1000;
  const submitted=rows.map((row,i)=>[$('x'+i).value.trim(),$('s'+i).value]),action=$('action').value;
  const expected=rows.some(r=>r.margin<=0)?'隔离复测':'常规复核';
  const errors=rows.filter((r,i)=>r.source[2]!==submitted[i][0]||r.status!==submitted[i][1]).length;
  const missed=rows.filter((r,i)=>r.margin<=0&&['限内',''].includes(submitted[i][1])).length;
  rec.attempts.push({elapsed,submitted,action,errors,missed});
  if(errors||action!==expected){
   store92();
   const empty=submitted.findIndex(([value])=>!value);
   const missing=submitted.findIndex(([,status])=>!status);
   const target=empty>=0?'x'+empty:missing>=0?'s'+missing:!action?'action':null;
   const tip=empty>=0?'请填写第 '+(empty+1)+' 行实测值，保留四位小数。':
    missing>=0?'请选择第 '+(missing+1)+' 行判定。':!action?'请先选择本单处置。':'请核对四位小数、判定和处置。';
   $('err').textContent=tip+'计时继续。';
   if(target)$(target).focus();
   return
  }
  rec.seconds=elapsed;rec.redo=elapsed-rec.attempts[0].elapsed;run92.entries.push(rec);delete run92.current;store92();ready92()
 }
}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&run92?.current){run92.current.focusLoss++;store92()}});
data92().then(data=>{all92=data;home92()}).catch(()=>main.textContent='请从线上演示或本机服务打开。')
