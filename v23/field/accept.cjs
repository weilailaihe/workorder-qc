'use strict';
const fs=require('fs'),assert=require('node:assert/strict'),vm=require('node:vm'),C=require('./chain'),X=require('./exchange'),Q=require('./engine'),H=require('./handoff'),sample=require('./samples.json')[0];
async function selection(){
  // Exercise the shipped event handlers, including filtered actions and canceled reset.
  const nodes=new Map();function elem(id){
    if(!nodes.has(id))nodes.set(id,{id,dataset:{},value:'',closest(){return this},scrollIntoView(){},showModal(){},close(){}});
    return nodes.get(id)
  }
  const ctx={Shift:require("./shift.js"),performance,Chain:C,Exchange:X,Handoff:H,sample,structuredClone,confirm:false,
    TextEncoder,Blob,URL,setTimeout:fn=>fn(),document:{createElement:()=>({click(){}}),getElementById:elem,addEventListener:(e,f)=>ctx.click=f},
    window:{confirm:()=>ctx.confirm,addEventListener:()=>{}}};
  const evalIn=code=>vm.runInNewContext(code,ctx);
  evalIn(fs.readFileSync('dispatch.js','utf8'));
  const click=id=>ctx.click({target:elem(id)});
  const search=v=>{elem('queryPart').value=v;elem('queryPart').oninput()};
  click('reset');search('P-0004');assert.match(elem('detail').innerHTML,/P-0004/);
  elem('position').onchange({target:{value:'仓库'}});
  elem('receipt').value='退回核查';click('back');
  assert.equal(evalIn('state.log.at(-1).id'),JSON.stringify(['L2000','P-0004']));
  assert.equal(evalIn('state.log.at(-1).k'),1);
  assert.equal(evalIn('state.tasks.get(state.a.items[0].id)[1].status'),'已补证');
  click('reset');assert.ok(evalIn('dirty'));search('NO-RESULT');
  assert.equal(evalIn('active'),-1);assert.ok(elem('alloc').disabled);assert.doesNotMatch(elem('detail').innerHTML,/button/);
  const n=evalIn('state.log.length');click('back');assert.equal(evalIn('state.log.length'),n);
  ctx.confirm=true;click('reset');click('next');assert.equal(evalIn('state.a.items[active].id'),evalIn('shown[0].id'));
  click('change');assert.match(elem('compare').innerHTML,/整件重开 4 项，按岗位重开 3 项/);click('confirmGo');
  assert.equal(evalIn('state.lastView.retained'),1);
  ctx.confirm=false;await evalIn('download()');assert.ok(evalIn('dirty'));
  click('reset');assert.equal(evalIn('state.series.length'),1);
  const verify=raw=>elem('verifyLocal').onchange({target:{files:[{size:raw.length,text:async()=>raw}]}});
  await verify('bad'.repeat(50));assert.ok(evalIn('dirty'));
  await verify(await H.wrap(evalIn('state')));assert.ok(!evalIn('dirty'));
  click('focus');assert.equal(evalIn('choice'),3);assert.ok(evalIn('state.a.items[active].blocked'));
  await elem('beginDrill').onclick();await elem('wrongDrill').onclick();await elem('rightDrill').onclick();
  assert.equal(evalIn('actions[0].accepted'),false);assert.equal(evalIn('actions[1].accepted'),true);
  assert.ok(evalIn('state.a.items[active].blocked'));
  return 'search, role, reset, empty, page, impact, focus'
}
async function run(){
  const ui=await selection();
  const data=C.fixture(sample),tables=Object.fromEntries(Object.keys(X.headers).map(k=>[k,X.table(data,k)]));
  const csv=X.load(tables,'检查单位'),row=csv.doc.rows[3];assert.equal(row.source,'EV100003');
  row.unit='';
  const parsed=X.load({...tables,tests:X.table(csv,'tests')},'缺单位');
  const part=C.analyze(parsed).items.find(x=>x.part==='P-0002');assert.ok(part.blocked);assert.equal(part.scope,'不能排除');
  const mixed=C.initial(parsed);assert.equal(mixed.a.unresolved.length,1);assert.match(C.report(mixed),/1 行不能排除（含单位待核 1 行）/);
  const F=require('./flow'),S=require('./scope'),source=require('./samples.json');
  let roundTrips=0;
  for(const o of [...source,require('./scale')(sample)]){
     const restored=F.parseCSV(F.csv(o));
     assert.deepEqual(Q.inspect(restored).lines,Q.inspect(o).lines);
     roundTrips+=restored.rows.length
  }
  assert.equal(roundTrips,10096);
  const raw=F.parseCSV(F.csv(sample));delete raw.rows[0].unit;
  const check=Q.inspect(raw);assert.ok(check.lines[0].unitMissing);assert.ok(F.create(raw,S(raw,check,Q)).unknown.includes(1));
  let units=0;
  for(const unit of ['',undefined,null,' ',true,'cm','μmm',[],['mm']]){
    for(const column of ['unit','eventUnit','repeatUnit']){
      const o={...sample,rows:[{...sample.rows[0],repeat:'20.014',[column]:unit}]};
      if(unit===undefined&&column!=='unit')continue;
      const result=Q.inspect(o);assert.ok(result.lines[0].unitMissing&&result.lines[0].error);units++;
    }
  }
  const s=C.demo(sample),head=JSON.parse(C.packet(s)),old={...head,version:23};
  assert.equal(C.restore(old).a.items.length,42);
  let oldBytes=0;
  for(let i=0;i<50;i++){
    const x={...s.data,doc:{...s.data.doc,rows:s.data.doc.rows.slice()}};
    oldBytes+=Buffer.byteLength(JSON.stringify(s.data));
    x.doc.rows[0]={...x.doc.rows[0],event:i%2?'20.008':'20.004'};C.revise(s,x);
    if(i===0){assert.equal(s.lastView.redo,3);assert.equal(s.lastView.retained,1);assert.ok(H.csv(s.lastView).includes('仓库'))}
  }
  oldBytes+=Buffer.byteLength(JSON.stringify(s.data));
  const packed=await H.wrap(s);assert.ok(Buffer.byteLength(packed)<96000000);
  assert.throws(()=>C.revise(s,s.data),/50/);assert.equal(s.series.length,50);
  const copy=await H.read(JSON.parse(packed));
  assert.equal(C.packet(copy),C.packet(s));assert.equal(copy.series.length,50);
  const altered=JSON.parse(packed);altered.body.data.doc.rows.edits[0][1].event='20.888';
  await assert.rejects(H.read(altered),/校验/);
  const shift=require('./shift.js'),script=require('node:crypto'),hist=[];
  for(let k=0;k<36;k++){
    const scenario=await shift.drill(sample,k);
    for(let i=0;i<scenario.files.length;i++){
      const f=scenario.files[i],shouldAccept=i===1,role=scenario.who;
      const auto=script.createHash('sha256').update(JSON.stringify(f.body)).digest('hex');
      const scriptOk=auto===f.checksum&&auto===scenario.code;
      let normal,accepted=false;
      try{await H.read(f);normal=true}catch{normal=false}
      try{
         const recovered=await shift.receive(f,scenario.code);
         accepted=C.tasks(recovered).some(t=>t.role===role&&t.id===scenario.target.id&&t.owner==='QT-'+k&&t.status==='重开')
      }catch{}
      assert.equal(normal,i!==3);assert.equal(scriptOk,shouldAccept);assert.equal(accepted,shouldAccept);
      hist.push({normal,scriptOk,accepted,shouldAccept})
    }
  }
  console.log('36 valid transfers, 144 invalid, read-only check accepted',hist.filter(x=>x.normal&&!x.shouldAccept).length,'invalid, digest script and product accepted',hist.filter(x=>(x.accepted||x.scriptOk)&&!x.shouldAccept).length,'invalid');
  console.log(JSON.stringify({ui,units,roundTrips,compactBytes:Buffer.byteLength(packed),oldRawTablesBytes:oldBytes,restored:copy.series.length,stoppedAt51:true,lateEditRejected:true}));
}
run().catch(e=>{console.error(e);process.exit(1)});