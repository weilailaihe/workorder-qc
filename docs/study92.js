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
 main.innerHTML='<h1>同一个人，复核 10 张英寸表</h1><div class="grid"><article><h2>操作说明</h2><p>每张表有四个点。按原表逐行填写或核对读值，标明限内、触限或越限，并选择处置建议。实测等于任一限值时按触限处理。读数单位为英寸，保留四位小数。</p><p>辅助方式预填读值和判断。两种方式都须核对并选择处置。每单点开始后计时，纠错时间计入。切出页面会留痕，刷新或离开记中止。</p>'+el('participant','匿名代号（英文字母或数字，每人首次参加一次）','')+'<p><label><input type="checkbox" id="consent"> 同意在本机保存匿名答题记录与计时，未预先查看测试答案</label></p><button id="start" class="hot">分配任务</button></article><article><h2>本机记录</h2>'+table('项目|结果',[['完成 / 中止',complete.length+' / '+(list92.length-complete.length)],['首答均正确且未切出',delta.length+' 对'],['手工减辅助时间中位数',both===null?'暂无':both.toFixed(2)+' 秒']])+'<p>结果未核验参与者身份。即使复核变快，也无法直接推断整单工时或工厂节省。辅助方式使用结构化原值，未测试图片误读或云端等待。</p><button id="export">导出全部匿名记录</button></article></div>';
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
 main.innerHTML='<h1>'+mode+'核对　·　第 '+(run92.entries.length+1)+' 单</h1><article>'+table('测点|下限|上限|原表实测|登记实测（英寸）|判定',rows.map((r,i)=>[r.point,...r.source,'<input style="width:105px" aria-label="第'+(i+1)+'行读值" inputmode="decimal" id="x'+i+'" value="'+(auto?r.source[2]:'')+'">',select(i,r.status)]))+'<p>等于上下限时选择触限。触限或越限均须隔离复测。核对完毕后再确认。</p><div class="row"><select id="action"><option value="">选择处置</option><option>隔离复测</option><option>常规复核</option></select><button class="hot" id="done">确认本单</button><button id="abort">中止</button></div></article>';
 store92();tick92=performance.now();
 $('abort').onclick=()=>{interrupt92();home92()};
 $('done').onclick=()=>{
  const elapsed=(performance.now()-tick92)/1000;
  const submitted=rows.map((row,i)=>[$('x'+i).value.trim(),$('s'+i).value]),action=$('action').value;
  const expected=rows.some(r=>r.margin<=0)?'隔离复测':'常规复核';
  const errors=rows.filter((r,i)=>r.source[2]!==submitted[i][0]||r.status!==submitted[i][1]).length;
  const missed=rows.filter((r,i)=>r.margin<=0&&['限内',''].includes(submitted[i][1])).length;
  rec.attempts.push({elapsed,submitted,action,errors,missed});
  if(errors||action!==expected){store92();$('err').textContent='读值、判断或处置有误，请核对四位小数并重新提交，计时继续。';return}
  rec.seconds=elapsed;rec.redo=elapsed-rec.attempts[0].elapsed;run92.entries.push(rec);delete run92.current;store92();ready92()
 }
}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&run92?.current){run92.current.focusLoss++;store92()}});
data92().then(data=>{all92=data;home92()}).catch(()=>main.textContent='请从线上演示或本机服务打开。')
