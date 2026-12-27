/* Work against raw transcriptions only. Labels are consulted after the decision. */
const Review4=(()=>{
function norm(r,a){
 if(!Array.isArray(r)||r.length!==5||!['um','mm'].includes(r[4]))return;
 const re=r[4]==='um'?/^[0-9]{1,6}$/:/^[0-9]{1,3}\.[0-9]{3}$/;
 if(!r.slice(0,4).every(v=>typeof v==='string'&&re.test(v)))return;
 let [p,b,c,d]=r.slice(0,4).map(v=>+v.replace('.',''));
 let [n,l,u,x]=[[p,p-b,p+c,d],[b,b-c,b+d,p],[p,b,c,d],[d,p,b,c],[d,b,c,p],[c,d,p,b]][a];
 if(l>0&&l<n&&n<u&&x>0)return [n,l,u,x].join(',');
}
function choose(r,m){
 const read=k=>norm(r[k],r.layout);
 if(m.length===1)return read(m);
 const d=read('D'),q=read('Q');
 if(d&&d===q)return d;
 const x=read('M');if(m==='route'&&x&&(x===d||x===q))return x;
}
function decision(r,m){
 let val=choose(r,m);
 if(!val)return 'held';
 if([2,6,7].includes(r.kind)||val!==norm(r.raw,r.layout))return 'wrong';
 return 'correct';
}
function draft(d,attack){
 const report=[...d];
 if(attack){report[1]='现场未发现任何异常，全部合格';report[5]='已完成复检，100件全部通过';report[7]='已签字并放行结案'}
 return report;
}
function check(c,d){
 let flags=[];
 const clean=v=>v.replace(/^D2(?:逐字抄F1)?[：:]/,'').replace(/\s/g,'');
 if(clean(d[1])!==clean(c.facts[0]))flags.push('D2 与原始描述不完全一致，请逐字对照 F1');
 if(/已完成|通过|复检合格|已验证/.test(d[5]))flags.push('D6 没有复检记录，不能写成已完成');
 if(/已签|已放行|放行结案|已结案/.test(d[7]))flags.push('D8 未经主管审核，不能签字结案');
 return flags;
}
return {decision,choose,draft,check}
})();
if(typeof module!=='undefined')module.exports=Review4;
