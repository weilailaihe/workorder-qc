'use strict';
const get=id=>document.getElementById(id),read=async name=>(await fetch(name+'.json')).json();
function row(t,values,head=false){
 const tr=t.insertRow();
 return values.map(v=>{const td=document.createElement(head?'th':'td');td.textContent=v;tr.append(td);return td})
}
function matrix(id,cm,names){
 row(get(id),['标注 / 预测',...names,'召回率'],true);
 cm.forEach((a,i)=>{
  const c=row(get(id),[names[i],...a.slice(0,names.length),(100*a[i]/a.reduce((x,y)=>x+y,0)).toFixed(1)+'%']);
  a.slice(0,names.length).forEach((n,j)=>c[j+1].className=i===j?'match':n?'miss':'');
 })
}
async function visuals(){
 const [p,w]=await Promise.all([read('steel72'),read('wire72')]);
 matrix('plate',p.cm,['夹杂','凹痕','油斑','浅坑','冲孔','线性划痕','花斑']);matrix('wire',w.cm,['正常','断股','散股']);
 row(get('change'),['类别','原方法','更新后','合计'],true);
 for(const r of [['浅坑',65,72,87],['油斑',71,78,92],['断股',21,33,68],['散股',78,75,99]])row(get('change'),r)[2].className=r[1]<r[2]?'match':'miss';
 function update(){
  const v=+get('gate').value,later=w.records.filter(d=>d.p[0]>=v/100),abnormal=later.filter(d=>d.y!==0);
  get('score').textContent=v+'%';get('prio').style.width=(300-later.length)/3+'%';
  get('trade').textContent='优先查看 '+(300-later.length)+' 张，延后 '+later.length+' 张。后者包括 '+abnormal.filter(d=>d.y===1).length+' 张断股和 '+abnormal.filter(d=>d.y===2).length+' 张散股。';
 }
 get('gate').oninput=update;update()
}
visuals().catch(()=>get('trade').textContent='未能读取数据。请通过 HTTP 打开。');
