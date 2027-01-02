'use strict';
const assert=require('node:assert/strict'),Q=require('./engine'),F=require('./flow'),L=require('./language'),W=require('./weights.json'),lex=require('./lexicon.json'),S=require('./scope'),C=require('./chain'),H=require('./handoff');
const {order,score}=require('./fresh.cjs');
const base='客户书面无条件批准全批让步。';
let errors=[],total=0;
for(const [tail,expected]of [
 ['不适用对象为VX-271','缺'],['除VX-271外，均按许可执行','缺'],['未覆盖VX-271','缺'],['唯独本件例外','缺'],['本次同意书现已停止执行','缺'],
 ['但批次L8从适用清单中删除','缺'],['只对 VX-2710 生效','缺'],['许可仅覆盖VX-272及VX-273','缺'],['但仅限首件','非齐'],
 ['范围清单未提供','查'],['编号VX-271的授权是否暂停？','查'],['后附修订单缺页，效力无法核实','查'],
 ['现收到两份文件，一份批准，一份撤销','查'],['关于VX-271，客户表示仍需确认','查'],['本件不再适用','缺'],
 ['签批限于上批','非齐'],['批复不含本次工位','缺'],['VX-271已从清单剔除','缺'],
 ['签批不包含 VX-2710','齐'],['前次函件已取消。现行书面批准有效。','齐'],['未暂停本件授权','齐'],
 ['本次没有撤销许可','齐'],['无任何附加条件。','齐'],['本函未失效。','齐'],
 ['客户只允许返修后再放行','非齐'],['但主管称许可已撤回，客户否认撤回','非齐']
]){
 const o=order('VX-271','L8',base+tail),r=score(o),c=L.online(r,['齐',o.notes[0].text,'原件'],['1111',o.notes[0].text]);
 const ok=x=>expected==='非齐'?x!=='齐':x===expected;
 if(!ok(c.code[2])||!ok(r.code[2]))errors.push([tail,expected,r.code[2],c.code[2]]);
 total++
}
for(const k of [0,1,2,3]){
 const o=order('AX1','RT54','凭证无法辨认。',k);o.notes=[];
 let x=score(o),q=F.create(o,x);
 assert.ok(q.items[0].certificate);assert.ok(q.items[0].states.includes('待核'));
 F.change(q,0,3,'待补证','ZZ5','补交原始记录','2027-01-08');assert.ok(!F.restore(o,x,q).approved);
 const alt=structuredClone(o);alt.part='AX2';assert.throws(()=>F.restore(alt,score(alt),q));
}
console.log('Unseen counterchecks',total,errors.length,JSON.stringify(errors));assert.equal(errors.length,0)
