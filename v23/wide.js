'use strict';
const el=id=>document.getElementById(id);
function cell(node,t,s,cls){let item=document.createElement(t);if(cls)item.className=cls;item.textContent=String(s);node.append(item);return item}
function table(elm,heads,rows){
 elm.replaceChildren();const t=cell(elm,'table',''),h=cell(cell(t,'thead',''),'tr',''),b=cell(t,'tbody','');
 heads.forEach(s=>cell(h,'th',s));
 for(const row of rows){const tr=cell(b,'tr','');row.forEach(s=>cell(tr,'td',s))}
}
const methods=['raw','sorted','mapped'],labels={raw:'整包混排',sorted:'整包按主键排序',mapped:'程序定位后复用回执',small:'保留同键原件',exact:'取唯一最新原件'};
const pct=(a,b)=>b?(a/b*100).toFixed(2)+'%':'—';
function main(){
 let counts=[],d=DATA.score;
 for(const a of methods){
   const x=d[a],bar=cell(el('bars'),'div','','bar');
   cell(bar,'div',labels[a]);const axis=cell(bar,'span','');cell(axis,'i','').style.width=pct(x.correct,x.total);
   cell(bar,'strong',x.correct+' / '+x.total+'　'+pct(x.correct,x.total));
   counts.push([labels[a],x.source,x.total-x.source,x.wrong_source_same,x.source-x.correct,x.unsafe])
 }
 table(el('table'),['处理方式','选对原件','没选对','错选但结论相同','原件对、结论错','误齐建议'],counts);
 el('basis').textContent='本组 '+(d.raw.total/6)+' 个完整配对包，涉及 '+d.raw.total+' 张已公开模拟工单。'+DATA.missing+' 组未完成双侧配对，另列在报告中。排序组同时提示了排列方式。';
 const rows=['raw','sorted'].flatMap(a=>[0,1,2,3].map(i=>{const v=DATA.positions[a+'-'+(i+1)];return [labels[a],(i*25)+'% 至 '+(i*25+25)+'%',v.total,v.source,pct(v.correct,v.total)]}));
 table(el('location'),['方案','原件位置','工单数','找对原件','整单正确率'],rows);
 const names=Object.keys(DATA.topic).filter(k=>k.startsWith('raw-')).map(k=>k.slice(4));
 table(el('topic'),['材料类别','数量','混排正确','排序正确','程序定位后复用回执正确'],names.map(k=>[k,DATA.topic['raw-'+k].total,...methods.map(a=>DATA.topic[a+'-'+k].correct)]));
 const v=DATA.intervals.sorted_vs_raw;
 el('interval').textContent='按 6 单一组、以组为单位重抽 5,000 次，排序与混排的正确率差为 '+v[0]+' 个百分点，95% 重抽样区间为 '+v[1]+' 至 '+v[2]+' 个百分点。各组会共享干扰材料，结果只描述本次任务。';
}
function detail(x){
 const area=el('detail');area.replaceChildren();if(!x)return;
 cell(area,'div',[x.id,x.key.join(' / '),x.topic,'模拟标准 '+x.y].join('　'),'text');
 cell(area,'div','当前原件 '+x.anchor+'　登记序 '+x.seq+'　'+x.text);
 const row=cell(area,'div','','cols');
 for(const a of methods){
   const [source,answer,why,pos,tail]=x[a],ok=x.anchor===source&&answer===x.y;
   const node=cell(row,'article','',ok?'ok':'no');
   cell(node,'div',labels[a]);cell(node,'b',(source||'缺答')+'　'+(answer||'无'));
   cell(node,'div',a==='mapped'?ok?'原件和内容均正确':'原件正确，内容判错':why);
   if(a!=='mapped')cell(node,'p','正确原件在第 '+pos+' 份');
   if(x[a+'Alt'])cell(node,'p','实际所选　'+x[a+'Alt']);
   cell(node,'small','回执尾号 '+(tail||'未记录'));
   cell(node,'div',a==='mapped'?'冻结记录序号（从 0 开始） '+x.i:'queue-'+String(x.g).padStart(3,'0')+'-2496-'+a);
 }
 if(x.match){
   cell(area,'h3','每次查 6 单的四种方案 · 组号 '+x.g);
   const part=cell(area,'div','','scroll');
   table(part,['方案','返回原件','结论','联合判定','回执尾号'],['raw','sorted','small','exact'].map(a=>{
     const [tail,id,value]=x.match[a];return [labels[a],id||'未返回',value||'未返回',id!==x.anchor?'原件错':value!==x.y?'内容错':'正确',tail||'—']
   }));
 }
}
let view=[],idx=0;
function show(){
 el('num').textContent=view.length?(idx+1)+' / '+view.length:'无匹配';
 detail(view[idx])
}
function filter(){
 const kind=el('filter').value,s=el('search').value.trim().toLowerCase();idx=0;
 view=DATA.data.filter(x=>{
   if(!(x.id+' '+x.key.join(' ')).toLowerCase().includes(s))return false;
   if(kind==='gain6'||kind==='drop6'){
     if(!x.match)return false;
     const ok=a=>x.match[a][1]===x.anchor&&x.match[a][2]===x.y;
     return kind==='gain6'?ok('exact')&&!ok('sorted'):ok('sorted')&&!ok('exact')
   }
   if(kind==='paired')return !!x.match;
   if(kind==='lost6')return x.match&&(x.match.exact[1]!==x.anchor||x.match.exact[2]!==x.y);
   if(kind==='saved')return x.sorted[0]!==x.anchor;
   if(kind==='lucky')return x.raw[0]!==x.anchor&&x.raw[1]===x.y;
   if(kind==='loss')return x.mapped[1]!==x.y;
   return true
 });show()
}
function control(){
 const c=DATA.controls;
 if(!c.exact){el('controlIntro').textContent='配对单尚不足，未纳入统计。';return}
 el('pick6').onclick=()=>{el('filter').value='paired';el('search').value='';filter();location.hash='examples'};
 const from=c.sorted,to=c.exact;
 const interval=DATA.intervals.exact_vs_sorted,flips=DATA.transitions;
 el('contrast').textContent='预先定位与整包排序相比，估算模型费下降 '+pct(from.cost-to.cost,from.cost)+'，主要因为输入变短。只在预先定位时答对 '+(flips.exact_only||0)+' 单，只在整包排序时答对 '+(flips.sorted_only||0)+' 单。正确率差为 '+interval[0]+' 个百分点，按包重抽样的 95% 区间为 '+interval[1]+' 至 '+interval[2]+' 个百分点。模型建议仍需人工复核。';
 el('controlIntro').textContent='抽取 '+c.exact.calls+' 个完整配对包，共 '+c.exact.total+' 单。每次查 6 单，四种处理方式均重新请求同一模型。仅按四键过滤会保留每单 6 份候选，进一步按登记序只留 1 份。';
 table(el('controls'),['处理方式','每包原件','选对原件','整单正确','误齐建议','中位秒数','合计估算费用'],['raw','sorted','small','exact'].map((a,j)=>{
   const x=c[a];return [labels[a],[2496,2496,36,6][j],x.source,x.correct,x.unsafe,x.median.toFixed(2),x.cost.toFixed(4)+' 元']
 }))
}
function spot(){
 const p=DATA.gauge.spot;if(!p?.total){el('spotIntro').textContent='尚未纳入完整配对。';return}
 const n=p.score.log8,sub=p.score['subset-rows8'];
 el('spotIntro').textContent='每张表 3,400 行。对 '+p.total+' 张完整配对模拟表抽查 '+n.total+' 件，其中 '+n.risk+' 件需要追查。独立十进制脚本与工单智检逐表核对完整追查集合，并与抽查标准交叉验证。';
 const keys=sub?['subset-log8','subset-sort8','subset-rows8']:['log8','sort8'];
 const labels=['混排全表','先按量具排序','只保留八件的全部测点'];
 const sample=p.score[keys[0]];
 const rows=keys.map((k,j)=>{
   const v=p.score[k];return [labels[j],v.exact+' / '+v.calls,v.correct+' / '+v.total,v.miss,v.extra,v.unknown,v.cost.toFixed(3)+' 元']
 });
 for(const a of ['独立十进制脚本','工单智检工作台'])rows.push([a,sample.calls+' / '+sample.calls,sample.total+' / '+sample.total,0,0,0,'无模型调用']);
 table(el('spotGrid'),['同批件对照','八件全对','逐件正确','明确漏追','明确误追','未判定','模型估算费'],rows);
 const view=el('spotExample');
 if(sub)cell(view,'p','上表仅计三组均有回执的 '+sub.calls+' 张表。全部双侧配对中，混排全对 '+n.exact+' 张，排序全对 '+p.score.sort8.exact+' 张。');
 const short=DATA.gauge.short;
 if(short?.total){
    const box=cell(view,'details','');cell(box,'summary','如果一张表只有 800 行呢？');
    cell(box,'p','另生成较短的模拟表，每张仍查 8 件。抽查内容与长表不同，差距还受样本类型与请求时段影响。');
    const tableBox=cell(box,'div','','scroll');
    table(tableBox,['方案','八件全对','逐件正确','漏追','误追','未判定'],['log8','sort8'].map((k,j)=>{
       const x=short.score[k];return [labels[j],x.exact+' / '+x.calls,x.correct+' / '+x.total,x.miss,x.extra,x.unknown]
    }));
    cell(box,'small','脚本与工作台均按整表复算，并核对抽查条件。')
 }
 const thought=p.score['four-reason8'];
 if(thought){
  cell(view,'h3','把同样的测点交给思考模式');
  cell(view,'p','在前 100 张抽查表中，对三组均取得回执的 90 张另请求开启思考模式。以下仅对照四组都有计量回执的 '+thought.calls+' 张，截断按失败计。对应的两组取行提示完全相同。');
  const add=cell(view,'div','','scroll');
  table(add,['方式','八件全对','逐件正确','漏追','误追','未判定','均秒 / 请求','模型费合计'],['rows8','reason8'].map((k,i)=>{
    const x=p.score['four-'+k];
    return [i?'取行并请求开启思考':'只取行',x.exact+' / '+x.calls,x.correct+' / '+x.total,x.miss,x.extra,x.unknown,(x.seconds/x.calls).toFixed(2),x.cost.toFixed(4)+' 元']
  }));
  cell(view,'small','请求参数为开启思考，输出上限同时从 96 提至 7,168 token。含网关排队时间。试验比较请求配置，无法验证服务端内部推理过程。');
 }
 const pair=cell(view,'div','','row');cell(pair,'b','选表看原始测点');
 const selector=cell(pair,'select','');selector.setAttribute('aria-label','八件抽查表');
 for(const x of p.examples)cell(selector,'option','检测表 '+(x.j+1)+(x.reason8?' · 四组':x.rows8?' · 三组':' · 两组')).value=x.j;
 const ticket=cell(pair,'select','');ticket.setAttribute('aria-label','待查批件');
 const notes=cell(view,'div',''),box=cell(view,'div','','scroll');
 function refresh(clear){
   const x=p.examples.find(v=>v.j===+selector.value);
   if(clear){ticket.replaceChildren();x.asks.forEach((q,j)=>cell(ticket,'option',q.join(' / ')).value=j)}
   const i=+ticket.value,q=x.asks[i];
   const read=s=>s==='1'?'追查':s==='0'?'未命中':'待核';
   notes.replaceChildren();
   cell(notes,'p','时窗（含起止）　'+x.alerts.map(a=>[a.gauge,a.from+' 至 '+a.to].join('　')).join('，'));
   cell(notes,'b',x.tags[i]+'　标准要求 · '+read(x.y[i]));
   cell(notes,'p',['log8','sort8','rows8','reason8'].flatMap((k,j)=>x[k]?[(j===3?'请求开启思考':labels[j])+'　'+read(x[k][1][i])+'（回执 '+x[k][0]+'）']:[]).join('　'));
   table(box,['批号','件号','量具','采集时序','采集编号','工位','读数','单位'],x.points.filter(r=>r[0]===q[0]&&r[1]===q[1]).map(r=>r.map(v=>v===''?'缺失':v)));
 }
 selector.onchange=()=>refresh(true);ticket.onchange=()=>refresh(false);refresh(true);
 table(el('why'),['方案','材料','总件数','正确','漏追','误追','未判定'],keys.flatMap((k,j)=>Object.entries(p.bytag).filter(([t])=>t.startsWith(k+'-')).map(([t,v])=>[labels[j],t.slice(k.length+1),v.total,v.correct,v.miss,v.extra,v.unknown])));
}
function strong(){
 const demo=DATA.trial,group=DATA.gauge.spot,x=group.examples.find(r=>r.j===demo?.j);
 if(!x?.reason8)return;
 const item=demo.rows[demo.k],piece=item[1],indices=x.asks.map((a,i)=>a[1]===piece?i:-1).filter(i=>i>=0);
 const v=group.score['four-reason8'],z=group.score['four-rows8'];
 el('strong').hidden=false;
 el('strongTitle').textContent='思考模式答对 '+v.correct+' / '+v.total+' 件。哪一件多追了？';
 el('strongDesc').textContent='取出相同的测点后，常规模式答对 '+z.correct+' 件。请求开启思考并放宽输出上限后，漏追 '+v.miss+' 件，误追 '+v.extra+' 件。检测表 '+(x.j+1)+' 中，两个批次都有 '+piece+'。';
 table(el('twin'),['批号','件号','标准','常规模式','思考模式','工作台与参考脚本'],indices.map(i=>[...x.asks[i],x.y[i],x.rows8[1][i],x.reason8[1][i],x.y[i]]));
 el('bounds').textContent='触限也需追查。下限 20.005 mm，上限 20.025 mm。时窗含两端，'+x.alerts.map(a=>a.gauge+' 为 '+a.from+' 至 '+a.to).join('，')+'。';
 table(el('strongRows'),['批号','件号','量具','采集时序','采集编号','工位','读数','单位'],x.points.filter(a=>a[1]===piece));
 el('strongVerdict').textContent='L20526 批有一次 20004 微米，折合 20.004 毫米，低于下限。L20530 批的三个读数均在范围内，采集时序也都晚于 G5 时窗终点。思考模式把两批都列入了追查。回执尾号 '+x.reason8[0]+'。错误发生的内部原因无法从答复判断。';
 el('replayPlace').replaceWith(el('live'));
}
function practice(){
 const t=DATA.trial;if(!t)return;
 el('live').hidden=false;
 const [lot,part,gauge,time,source,station,v,unit]=t.rows[t.k];
 const other=t.truth.filter(k=>k[1]===part).map(k=>k[0]).join('、');
 el('before').textContent='检测表 '+(t.j+1)+' 中，'+other+' 批的 '+part+' 已列入追查。另一个批次 '+lot+' 也有 '+part+'，采集编号 '+source+'，原值 '+v+' '+unit+'。把这条读数换掉，看看清单会多哪一件。';
 function run(pair){
   try{
     const v=testReading(t,pair);
     const parts=xs=>xs.map(k=>k.join('/')).join('、')||'无';
     el('after').textContent='当前 '+v.obj.value+' '+(v.obj.unit||'未标单位')+'　追查 '+t.truth.length+' → '+v.count+' 件。新增 '+parts(v.added)+'。移出 '+parts(v.removed)+'。原批次的同号件仍需追查。';
   }catch(e){el('after').textContent='数据未能复算，需核实。'+e.message}
 }
 el('tryReading').onclick=()=>run(el('pickReading').value.split(','));
 el('restoreReading').onclick=()=>run(null);
 el('pickReading').onchange=()=>{el('after').textContent='已选择读数，请重新复算。'};
 run(null)
}
function meters(){
 const d=DATA.gauge;
 if(!d.total){el('gaugeIntro').textContent='该组尚未汇总。';return}
 el('gaugeIntro').textContent=d.total+' 张有双侧计量回执的试运行模拟表，每表 '+d.rows+' 行，核对量具时窗、毫米与微米换算、触限和单位缺失。任何一个测点满足条件，就要把该批次和件号纳入清单。';
 table(el('meter'),['方案','整表全对','漏追工件','误追工件','重复列件','遗漏涉及表数','无效答复'],['aslogged','bytool','script','app'].map((a,i)=>{
    const t=d.score[a];return [['整包混排','按量具和时序排序','十进制脚本','工单智检'][i],t.correct+' / '+d.total,t.missing,t.extra,t.duplicates,t.missTicket,d.total-t.valid]
 }));
 const target=el('measure'),summary=cell(target,'details','');cell(summary,'summary','逐表检查遗漏和额外列出的工件');
 const list=cell(summary,'select','');list.setAttribute('aria-label','量具模拟表序号');
 for(const q of d.examples)cell(list,'option','检测表 '+(q.j+1)).value=q.j;
 const body=cell(summary,'div','');
 function showParts(){
   const q=d.examples.find(a=>a.j===+list.value);if(!q)return;body.replaceChildren();
   cell(body,'p',q.alerts.map(x=>x.gauge+'　'+x.from+' 至 '+x.to).join('，'));
   const ok=q.truth.map(k=>k.join('/'));cell(body,'div','参考清单　'+ok.join('，'));
   for(const arm of ['aslogged','bytool']){
     const x=q[arm],got=(x.output||[]).map(k=>k.join('/'));cell(body,'h3',(arm==='aslogged'?'混排':'排序')+'　回执尾号 '+x.tail);
     cell(body,'div','遗漏　'+(ok.filter(i=>!got.includes(i)).join('，')||'无'));
     cell(body,'div','额外　'+(got.filter(i=>!ok.includes(i)).join('，')||'无'));
     if(!x.output)cell(body,'p',x.code==='limit'?'已达输出上限，清单截断':'未取得可用清单')
   }
 }
 list.onchange=showParts;showParts()
}
let last='';
function reset(){last='';el('download').disabled=true;el('answer').textContent='数据已切换，请重新定位。'}
function lookup(){
 reset();
 try{
   if(el('packet').value.length>16000000)throw Error('输入过大，请分批处理');
   const {rows,asks}=JSON.parse(el('packet').value);
   if(!Array.isArray(asks)||asks.length<1||asks.length>500)throw Error('一次查询 1 至 500 个对象');
   const index=EvidenceIndex(rows),result=asks.map(ask=>{
     const r=index(ask);
     return {ask,source:r.hit?.[0],match:r.matching,sequence:r.hit?.[5],text:r.hit?.[6],reason:r.why,unverifiedRows:r.unknown.length,approved:false}
   });
   el('answer').replaceChildren();
   for(const x of result.slice(0,12))cell(el('answer'),'p',x.ask.slice(0,4).join(' / ')+'　'+(x.reason||('定位 '+x.source+'　登记序 '+x.sequence+'　'+x.text)));
   last=JSON.stringify(result,null,2);el('download').disabled=false;
   cell(el('answer'),'small','已查询 '+result.length+' 个对象，显示前 12 条。请核对来源和处置权限。')
 }catch(e){el('answer').textContent='请检查输入。'+e.message}
}
el('filter').onchange=el('search').oninput=filter;
for(const [id,step]of [['prev',-1],['next',1]])el(id).onclick=()=>{if(view.length){idx=(idx+step+view.length)%view.length;show()}};
el('sample').onclick=()=>{el('packet').value=JSON.stringify(DATA.template);reset()};
el('tie').onclick=()=>{
 try{
   const data=JSON.parse(el('packet').value),first=EvidenceIndex(data.rows)(data.asks[0]).hit;
   if(!first)throw Error('第一单已转待核，请恢复样例');
   const row=first.slice();row[0]='同序异文模拟';row[6]='冲突内容，核实签发方';data.rows.push(row);
   el('packet').value=JSON.stringify(data);lookup()
 }catch(e){reset();el('answer').textContent=e.message}
};
el('match').onclick=lookup;
el('packet').oninput=reset;
el('download').onclick=()=>{if(!last)return;const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([last],{type:'application/json'}));link.download='QC-原件定位.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),4000)};
main();filter();control();spot();meters();strong();practice();
el('packet').value=JSON.stringify({asks:DATA.template.asks.slice(0,1),rows:DATA.template.rows.filter(x=>x.slice(1,5).every((v,i)=>v===DATA.template.asks[0][i]))});lookup();