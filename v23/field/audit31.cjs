'use strict';
// Already-public records only. Recompute from the selected raw texts, not labels.
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const V=process.argv[2],read=name=>JSON.parse(fs.readFileSync(path.join(V,name+'.json'),'utf8'));
const Q=require('./engine'),F=require('./flow'),S=require('./scope'),L=require('./language'),lex=require('./lexicon.json'),W=require('./weights.json');
const totals=[];
for(const folder of ['first/','second/','']){
 const doc=read(folder+'proof/questions'),frozen=read(folder+'proof/predictions');
 assert.equal(doc.length,4800);assert.equal(frozen.length,4800);
 let candidate=[],unassigned=[],oldN=0,retained=0;
 for(const [i,o] of doc.entries()){
    const p=frozen[i],r=L.local(S(o,Q.annotate(Q.inspect(o),W),Q),lex);
    assert.equal(r.selected?.i,p.line);assert.deepEqual(r.code.slice(0,2),p.local.slice(0,2));
    assert.deepEqual(r.trace.gaugeRows,p.hits);assert.equal(r.trace.affectedParts,p.parts);
    const res=L.online(r,[p.direct,r.selected.text,Q.want[o.kind]],null);
    assert.equal(res.approved,false);assert.equal(r.approved,false);
    const b=F.create(o,r);
    if(r.code[2]!=='齐'&&!b.items.some(x=>x.certificate&&x.part===o.part&&x.lot===o.lot))unassigned.push(o.id);
    if(!p.hits.length&&!p.local[0]&&!p.local[1]&&p.local[2]==='缺'){
      oldN++;
      const saved=F.restore(o,r,JSON.parse(F.packet(o,b)).handoff);
      if(saved.items.some(x=>x.certificate)&&F.sheet(saved).split('\r\n').length>1)retained++;
    }
    candidate.push([r.code[2],res.code[2],r.selected.analysis?.rule||'']);
 }
 assert.equal(unassigned.length,0);
 const ans=read(folder+'proof/answers'),group=new Map();
 const row={folder:folder||'final',n:doc.length,oldN,retained};
 for(const [col,k] of ['local','code'].entries()){
   let yes=0,danger=0,changed=0,better=0,worse=0,excess=0,matrix={};
   for(let i=0;i<doc.length;i++){
     const y=ans[i].y,a=candidate[i][col],prev=frozen[i][k][2];
     yes+=+(a===y);danger+=+(a==='齐'&&a!==y);changed+=+(prev!==a);better+=+(prev!==y&&a===y);worse+=+(prev===y&&a!==y);
     excess+=+(a==='查'&&y!=='查');matrix[y+a]=(matrix[y+a]||0)+1;
     if(a!==y){
        const key=ans[i].group.split('-').slice(1).join('-')+' '+k+' '+y+'→'+a+' '+candidate[i][2];
        if(!group.has(key))group.set(key,{n:0,i:doc[i].id,example:doc[i].notes[frozen[i].line-1].text});
        group.get(key).n++
     }
   }
   row[k]={yes,danger,changed,better,worse,excess,matrix};
 }
 row.errors=[...group.entries()].sort((a,b)=>b[1].n-a[1].n);
 console.log('REPLAY',JSON.stringify(row));totals.push(row)
}
