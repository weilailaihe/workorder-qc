'use strict';
/* All report and score text is untrusted. Use text nodes throughout. */
(() => {
 const el=id=>document.getElementById(id);
 const out=(id,s)=>el(id).textContent=s;
 let batch,selected=2,turn=0,mark=0,seen=new Set();
 const add=(root,tag,s)=>{const x=document.createElement(tag);x.textContent=s;root.append(x);return x};
 function show(n){
  if(!batch)return;
  selected=n;el('lookup6').value=n+6000;
  const row=batch.cases[n],a=row.docs;
  out('auditFacts',a[0]+' '+a[2]);out('auditContext',a[1].station+' · '+a[1].note);
  const table=el('raw6');table.replaceChildren();
  for(const [i,r] of a[1].rows.entries()){
   const tr=add(table,'tr','');for(const x of [i+1,...r])add(tr,'td',x);
  }
  const list=el('parts6');list.replaceChildren();
  for(const [i,text] of row.draft.entries()){
   const b=add(list,'button','');b.type='button';b.setAttribute('aria-pressed','false');
   add(b,'strong','D'+(i+1));add(b,'span',text);
   b.onclick=()=>b.setAttribute('aria-pressed',String(b.getAttribute('aria-pressed')!=='true'));
  }
  out('feedback6','仅标记与证据冲突的段落。整篇无错时直接核对。');
  el('answers6').replaceChildren();el('judge6').disabled=false;
 }
 function reveal(){
  const row=batch.cases[selected], buttons=Array.from(el('parts6').children);
  const flags=buttons.flatMap((b,i)=>b.getAttribute('aria-pressed')==='true'?[i+1]:[]);
  const same=JSON.stringify(row.answer)===JSON.stringify(flags);
  const label=ids=>ids.length?ids.map(i=>'D'+i).join('、'):'未标记';
  for(const [i,b] of buttons.entries()){
   b.disabled=true;
   if(row.answer.includes(i+1)){b.classList.add('conflict6');add(b,'b','冲突')}
   else if(flags.includes(i+1))add(b,'b','多标');
  }
  if(!seen.has(selected)){seen.add(selected);turn++;mark+=Number(same)}
  out('tally6','首次答对 '+mark+' / '+turn);
  out('feedback6',(same?'核对一致。':'请回查证据。')+'你的选择为 '+label(flags)+'。预设冲突为 '+label(row.answer)+'。'+row.kinds.join('、'));
  const list=el('answers6');
  for(const [key,name] of [['M','千问 Max 直接审核'],['D','DeepSeek 结合复算审核']]){
   const group=batch[key][Math.floor(selected/4)],resp=group.out[row.id];
   const block=resp?.block;
   const valid=Array.isArray(block)&&block.every(i=>Number.isInteger(i)&&i>=1&&i<=8);
   add(list,'h3',name+' · '+(valid?label([...new Set(block)]):'未取得有效结果'));
   add(list,'p',(valid?String(resp.why||'理由未返回'):'需人工复核')+'　回执 '+(group.trace?.tail||'无'));
  }
  el('judge6').disabled=true;
 }
 el('judge6').onclick=reveal;
 el('jump6').onclick=()=>{
  const n=Number(el('lookup6').value)-6000;
  if(!Number.isInteger(n)||n<0||n>=320)return out('feedback6','请输入 6000 至 6319 的编号。');
  show(n)
 };
 el('random6').onclick=()=>{
  const ids=batch.cases.map((_,i)=>i).filter(i=>!seen.has(i)&&i!==selected);
  show(ids.length?ids[Math.floor(Math.random()*ids.length)]:(selected+1)%320)
 };
 el('a3').addEventListener('click',async()=>{
  if(batch)return;
  try{
   const res=await fetch('review6.json');
   if(!res.ok)throw Error();
   batch=await res.json();show(selected);
   el('random6').disabled=el('jump6').disabled=false;
  }catch{out('feedback6','验证记录加载失败，重新点击报告核查可重试。')}
 });
})();
