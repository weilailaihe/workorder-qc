'use strict';
function locate(pack,size,conflict=false){
 const view=pack[size],items=view.rows.slice(),[lot,station,part,rev]=pack.key;
 if(conflict){let x=items.find(a=>a[0]===view.correct).slice();x[0]='模拟复本';x[6]='同序异文，需核对原件';items.push(x)}
 const notes=items.map(([source,lot,station,part,rev,seq,text])=>({source,lot,station,part,rev,seq,text,form:'原件',role:pack.role}));
 const o={...pack.base,notes},Q=typeof module==='undefined'?QC21:require('./engine'),r=Q.inspect(o);
 const hit=r.selected?items[r.selected.i-1]:null,model=items.find(x=>x[0]===view.picked);
 const exact=x=>x.slice(1,5).every((v,i)=>v===pack.key[i]);
 const mismatch=!model?'没有匹配的原件号':!exact(model)?['批号','工位','件号','修订号'].filter((k,i)=>model[i+1]!==pack.key[i]).join('、')+'不符':model[0]===view.correct?'原件匹配':'同一对象的较早记录';
 return {view,items,hit,model,exact,mismatch}
}
function economics([n,f,sec,extra,w,old,sub,setup,maint,c]){
 if([n,f,sec,extra,w,old,sub,setup,maint,c].some(x=>!Number.isFinite(x)||x<0||x>1e6)||!Number.isInteger(n)||!n||f>100||!w)return null;
 const rate=f/100,fees=sub+setup/12+maint+n*c-old,other=(1-rate)*extra,net=n*(rate*sec-other)*w/3600-fees;
 return {net,breakeven:rate?Math.max(0,(fees*3600/n/w+other)/rate):null}
}
if(typeof module!=='undefined')module.exports={locate,economics};
else{
 const get=x=>document.getElementById(x);
 const txt=(pos,t)=>{get(pos).textContent=t};
 function add(node,type,t){let a=document.createElement(type);a.textContent=t;node.append(a);return a}
 let clash=false,active;
 for(let [i,p] of packs.entries())add(get('id'),'option',(i+1)+' · '+p.base.id).value=i;
 function page(){
    const size=get('size').value,p=packs[+get('id').value],r=active=locate(p,size,clash),v=r.view,m=r.model,h=r.hit;
    txt('subject',p.key.join('　  /　  ')+'　　主题 '+QC21.names[p.base.kind]+'　　模拟标准 '+p.y);
    txt('stress',clash?'已额外插入同序原件。左侧保留原测试回执，右侧重新定位，不计入测试。':'');
    txt('clash',clash?'撤销同序冲突':'模拟同序冲突');
    function card(id,title,t,source,msg,detail){
       const node=get(id);node.replaceChildren();add(node,'small',title);add(node,'strong',t);add(node,'p',source?.[6]??'没有可唯一绑定的原文');add(node,'b',msg);add(node,'div',detail)
    }
    card('raw','把 '+size+' 份原件交给模型',v.picked+'　'+v.label,m,r.mismatch,'登记序 '+(m?.[5]??'—')+'　回执尾号 '+v.tail);
    card('mapped','先定位，再读取该条模型回执',h?h[0]+'　'+p.single.label:'转人工待核',h,h?'四项一致，取唯一最新登记':'最高登记序并列，停止复用答案',h?'登记序 '+h[5]+'　回执尾号 '+p.single.tail:'没有新增调用');
    const line=x=>x.raw+'，'+x.seconds.toFixed(2)+' 秒，估算 '+x.fee.toFixed(6)+' 元';
    txt('fees','整包 '+line(v)+'。选定后逐单 '+line(p.single)+'。费用来自调用回执，未计本地查找时间。');rows()
 }
 function rows(){
    const r=active,term=get('search').value.trim().toLowerCase(),pick=get('list').value;
    const subset=r.items.filter(x=>(pick==='all'||(pick==='hits'?r.exact(x):[r.hit,r.model].includes(x)))&&x.join(' ').toLowerCase().includes(term));
    txt('stat',subset.length+' / '+r.items.length+' 份');const tb=get('rows');tb.replaceChildren();
    for(let x of subset){const tr=add(tb,'tr','');tr.className=x===r.hit?'hit':x===r.model?'miss':'';x.forEach(s=>add(tr,'td',s))}
 }
 function reset(){clash=false;get('search').value='';get('list').value='diff';page()}
 get('clash').onclick=()=>{clash=!clash;get('list').value=clash?'hits':'diff';get('search').value='';page()};
 get('next').onclick=()=>{let i=+get('id').value;for(let n=0;n<packs.length;n++){i=(i+1)%packs.length;const q=packs[i][get('size').value];if(q.picked!==q.correct)break}get('id').value=i;reset()};
 get('id').onchange=get('size').onchange=reset;get('list').onchange=get('search').oninput=rows;
 get('id').value=packs.findIndex(p=>p[192].picked!==p[192].correct);reset();
 function cost(){
  const x=economics([...document.querySelectorAll('#cost input')].map(a=>a.valueAsNumber));
  txt('ret',!x?'请填写非负有效数字，月工单量为正整数，时薪为正，适用比例不超过 100%。':'相对脚本每月'+(x.net<0?'净亏 ':'净余 ')+Math.abs(x.net).toFixed(2)+' 元。'+(x.breakeven==null?'没有适用工单。':'受益单至少需节省 '+x.breakeven.toFixed(3)+' 秒才能保本。')+(x.net<=0?'建议保留现有流程。':'仅建议进入计时验证。'))
 }
 for(let a of document.querySelectorAll('#cost input'))a.oninput=cost;
 for(let [name,v]of Object.entries({zero:[100,0,0,0],partial:[20,300,15,.015],all:[100,300,0,.015]}))get(name).onclick=()=>{['f','sec','extra','c'].forEach((key,i)=>get(key).value=v[i]);cost()};
 cost()
}