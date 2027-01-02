'use strict';
const el=id=>document.getElementById(id),a=el('round'),b=el('bucket'),n=el('num'),esc=t=>String(t??'—').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
const problem=(z,y)=>z&&(!z[0]&&y[0]||!z[1]&&y[1]||z[2]==='齐'&&y[2]!=='齐');
let ids=[],i=0;
function select(start=0){
 ids=INPUT[a.value].flatMap(([q,y,t,h],j)=>{
  const z=t.pred;
  return (b.value==='all'||b.value==='diff'&&!equal(z,y)||b.value==='risk'&&problem(z,y)||b.value==='manual'&&y[2]==='查'||b.value==='counter'&&h.length>1)?[j]:[]
 });
 i=Math.max(0,ids.indexOf(start));display()
}
function format(c){
 return !c?'缺答，计错':[(c[0]?'触限或越限':'数值未触限'),(c[1]?'读数有冲突':'四值相符'),({齐:'满足凭证要求',缺:'明确缺项',查:'转人工待核'})[c[2]]].join('　·　')
}
function display(){
 el('no').textContent=ids.length?(i+1)+' / '+ids.length:'0 份';el('prev').disabled=i===0;el('next').disabled=i>=ids.length-1;
 if(!ids.length){el('review').textContent='没有符合条件的记录。';return}
 const j=ids[i],[q,y,t,h]=INPUT[a.value][j],r=QC21.annotate(QC21.inspect(q),W),u=q.rows[0];
 n.value=j+1;const z=a.value==='confirmation'?reconcile(r,t.claim,t.ref):QC21.fuse(r,t.claim,t.ref);
 const txt=t.claim?(a.value==='validation'?'模型返回 '+t.claim[0]+'，程序绑定完整原文':a.value==='confirmation'?'条件码 '+t.claim[3]+'，程序解析为 '+t.claim[0]:'模型返回 '+t.claim[0]):'没有有效答复';
 el('review').innerHTML='<aside><b>'+(equal(t.pred,y)?'与参考一致':problem(t.pred,y)?'风险误判，建议回查':'与参考有差异')+'</b>　'+esc(q.product)+'　'+esc(q.lot)+' · '+esc(q.part)+' · '+esc(q.station)+' · '+esc(q.rev)+'</aside>'+
 '<h2>测量与凭证</h2><p>上下限 '+esc(u.min)+' 至 '+esc(u.max)+' mm。三份登记为 '+[u.value,u.copy,u.report].map(esc).join(' / ')+'，独立采集为 '+esc(u.event)+'。</p>'+
 '<p><b>'+r.kind+'</b>　按完整范围选登记序最大的一条。下列原文来自封存工单。</p>'+
 q.notes.map((m,k)=>'<div class="entry '+(k+1===r.selected?.i?'focus':'')+'">'+(k+1===r.selected?.i?'当前选中':'未采用')+'　'+[m.source,m.lot,m.part,m.station,m.rev,'登记序 '+m.seq].map(esc).join(' · ')+'<br>'+esc(m.text)+'</div>').join('')+
 '<h2>逐项对照</h2><p>本地复算　'+format(r.code)+'<br>封存预测　'+format(t.pred)+'<br>命题参考　'+format(y)+'</p><p>'+esc(txt)+'。</p><p>引文　'+esc(t.claim?.[1])+'</p><p>反证　'+esc(t.ref?.join(' · ')??(h.length>1?'无有效反证回执':'未触发'))+'</p><p>程序提示　'+esc(z.reason.join('。')||'仍须有权限的人确认')+'</p><p><button id="again">用原回执重算</button>　<span id="check"></span></p><small>'+h.map(x=>'尾号 '+esc(x.tail)+' · '+x.seconds.toFixed(2)+' 秒 · '+(x.input+x.output)+' Token').join('<br>')+'</small>';
 el('again').onclick=()=>{
  const x=QC21.annotate(QC21.inspect(q),W),v=a.value==='confirmation'?reconcile(x,t.claim,t.ref):QC21.fuse(x,t.claim,t.ref);
  el('check').textContent=(equal(v.valid?v.code:null,t.pred)?'重算与封存一致。':'重算结果与封存不同，请核查版本。')+format(v.valid?v.code:null);
 }
}
a.onchange=b.onchange=()=>select();el('prev').onclick=()=>{if(i>0)i--;display()};el('next').onclick=()=>{if(i<ids.length-1)i++;display()};el('locate').onclick=()=>{if(n.checkValidity()){b.value='all';select(+n.value-1)}};
const args=new URLSearchParams(location.search);if(Object.hasOwn(INPUT,args.get('r')))a.value=args.get('r');if(args.has('i'))b.value='all';select(Math.max(0,Number(args.get('i'))-1));