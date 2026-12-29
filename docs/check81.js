'use strict';
const by=id=>document.getElementById(id),names=['正常','断股','散股'];
async function read(n){const r=await fetch(n+'.json');if(!r.ok)throw Error();return r.json()}
async function main(){
 const [a,b,s,flow]=await Promise.all(['screen81','wire8','summary81','workflow81'].map(read));
 const choices=[136,138,86,202,201,0];
 function show(j){
  const ix=choices[j],v=a[ix],old=b.records[ix];
  const cv=by('wire'),ctx=cv.getContext('2d'),im=new Image();
  cv.dataset.selected=String(j);
  ctx.clearRect(0,0,cv.width,cv.height);
  im.onload=()=>{
    if(cv.dataset.selected!==String(j))return;
    const [x,y]=v.spot,scale=Math.min(1,330/im.width);
    const ox=(1160-im.height*scale)/2,oy=177+im.width*scale/2;
    ctx.save();ctx.translate(ox,oy);ctx.rotate(-Math.PI/2);ctx.scale(scale,scale);ctx.drawImage(im,0,0);
    ctx.strokeStyle='#b61724';ctx.lineWidth=4/scale;ctx.strokeRect(x-38,y-38,76,76);ctx.restore();
    ctx.drawImage(im,x-38,y-38,76,76,46,365,280,280);
    ctx.fillStyle='#142e41';ctx.font='bold 36px sans-serif';ctx.fillText('局部放大 · 原图 76 × 76 px',375,461);
    ctx.font='31px sans-serif';ctx.fillText('红框提示纹理变化最强的位置',375,526);
    ctx.fillText('请同时检查整段铜丝',375,586)
  };
  im.src=by('original').href='strand81-'+j+'.jpg';
  by('truth').textContent='原始标注 · '+names[v.y];
  by('before').textContent=names[old.guess];by('after').textContent=names[v.guess];
  by('judgment').textContent=(v.guess===v.y?'本次判对。':v.guess===0?'漏检。需回查原件。':'误判。需回查原件。')+' 原图建议检查位置 x = '+v.spot[0]+'，y = '+v.spot[1]+'，由局部纹理变化推算，未经人工定位标注。';
  by('stamp').textContent='第 '+(v.fold+1)+' 折　·　原始像素坐标以竖图左上角为原点　·　SHA-256 前缀 '+v.sha.slice(0,12);
  document.querySelectorAll('.sample').forEach((el,k)=>el.setAttribute('aria-pressed',String(k===j)))
 }
 ['找回的断股','仍漏检的断股','误报的正常件','正确的散股','漏检的散股','正确的正常件'].forEach((t,j)=>{
  const el=document.createElement('button');el.className='sample';el.textContent=t;el.onclick=()=>show(j);by('strip').append(el)
 });
 show(0);
 by('matrix').innerHTML=s.matrix.map((row,i)=>'<tr><td>'+names[i]+'</td>'+row.map((v,j)=>'<td>'+(i===j?'<strong>'+v+'</strong>':v)+'</td>').join('')+'</tr>').join('');
 const details=[
 '300 份新合成报告含厘米、毫米、微米、复合句和非标准行号。按整份错误段号集合计，原本机规则匹配 '+s.first+' 份，新规则匹配 '+s.local+' 份。使用同一项目生成的模板，不代表自由文本准确率。主管可以在本机选择逐段核查，无需调用额度。',
 '此前 D 组 100 份单审，主站首轮与规则合并匹配 83 份。修正分工误报后，同一批回执重放匹配 '+s.originalReplay.u[0]+' 份，仍缺 '+s.originalReplay.u[1]+' 份。缺回执时保留本地提示，继续要求主管核查。未计为模型通过。',
 '60 套本地模拟，'+flow.filter(x=>x.fault).length+' 套注入一次超时或缺字段。其中 20 张资料冲突按预期中止，40 张完成两轮复测。服务端、数据库和角色审批使用项目代码。模型响应由测试脚本提供，不计入主站首轮成功率。'
 ];
 const tabs=['one','two','three'];
 tabs.forEach((id,i)=>by(id).onclick=()=>{by('detail').textContent=details[i];tabs.forEach((k,j)=>by(k).classList.toggle('hot',i===j))});by('one').click()
}
main().catch(()=>{by('judgment').textContent='请用在线地址或离线包启动脚本加载验证数据。'})
