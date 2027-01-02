'use strict';
const {order,score}=require('./fresh.cjs'),assert=require('node:assert/strict'),L=require('./language.js');
const probes=[
 [0,'仓库保管员将零件混堆在合格品库位，系统已登记隔离。','缺'],
 [0,'台账提交成功，实物仍和待发件混放。','缺'],
 [0,'迁库期间凭证遗失，是否已经登记隔离暂时无法确定。','查'],
 [0,'台账登记完成但实物与其他件共用货位。','缺'],
 [0,'记录已保存。是否仍有混装尚不明确。','查'],
 [2,'本批零件已全数检测，5个不合格。','缺'],
 [2,'所有正式件已复测，本轮仍有超差。','缺'],
 [2,'本次逐一复检，逐件通过，未发现异常。','齐'],
 [2,'逐一复测后有无不合格品尚无法确认。','查'],
 [2,'全数重检，本次复测结果未达标。','缺']
];
let errors=[];
for(let [k,text,y]of probes){
 const o=order('QM-17','QC1',text,k),r=score(o),a=L.online(r,['齐',text,'核对'],['1111',text]);
 if(r.code[2]!==y||a.code[2]!==y)errors.push([text,y,r.code[2],a.code[2]])
}
console.log('State probes',probes.length,errors);assert.equal(errors.length,0)