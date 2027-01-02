'use strict';
const fs=require('fs'),path=require('path'),vm=require('vm'),A=require('node:assert/strict'),V=process.argv[2];
const web=fs.existsSync(path.join(V,'web/index.html'))?path.join(V,'web'):path.join(V,'../docs/v23');
const scripts=n=>[...fs.readFileSync(path.join(web,n+'.html'),'utf8').matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
function shell(){
 const nodes=new Map(),el=id=>{if(!nodes.has(id))nodes.set(id,{id,value:'',dataset:{},children:[],checkValidity:()=>true,showModal(){},close(){},scrollIntoView(){},closest(){return this}});return nodes.get(id)};
 const ctx=vm.createContext({console,setInterval:()=>{},setTimeout:()=>{},performance,structuredClone,TextEncoder,Blob,URL,URLSearchParams,window:{confirm:()=>true,addEventListener(){}},document:{getElementById:el,addEventListener:(e,f)=>ctx[e]=f,querySelectorAll:()=>[],createElement:()=>({click(){}})},location:{hash:'',search:'',hostname:'localhost'}});
 return [el,x=>vm.runInContext(x,ctx),id=>ctx.click({target:el(id)})]
}
{
 const [el,run]=shell();
 for(const script of scripts('lab'))run(script);
 for(let start=0;start<2;start++)for(let variant=0;variant<8;variant++){
  run('round=0;log=[];order='+start+';seed='+variant+';start()');
  for(let j=0;j<2;j++){
    if(j)el('again').onclick();
    el('pick').value='incorrect';el('next').onclick();A.equal(run('tries'),1);
    for(const s of [run('base.source'),run('Lab.truth(idx).state'),run('diff.read'),'检验、工艺、主管',run("'Q'+(idx+3)")]){
      el('pick').value=s;el('next').onclick()
    }
  }
  A.equal(run('log.length'),2);A.ok(run('log.every(x=>x.attempts.length===6&&x.rework===1)'));
 }
}
{
 const [el,run,click]=shell();
 for(const s of scripts('trace'))run(s);
 click('omit');click('confirmGo');A.equal(run('state.a.items.filter(x=>x.held).length'),3);
 A.ok(run("Chain.csv(state).includes('P-0156')"));
 A.ok(run("Chain.report(state).includes('移出待确认 3 件')"));
 click('change');click('confirmGo');
 A.equal(run("Chain.tasks(Chain.restore(JSON.parse(Chain.packet(state)))).filter(x=>x.k===3&&x.scope==='移出待确认'&&x.owner==='QA01'&&x.due==='2027-01-08').length"),3);
 click('restoreRows');click('confirmGo');A.equal(run("state.a.items.filter(x=>x.held).length"),0);A.equal(run("state.a.items.length"),42);
}
{
 const [el,run]=shell();
 for(const s of scripts('index'))run(s);
 run('choose(11);tab=2;paint()');
 A.equal(run('r.code[2]'),'缺');A.ok(!run("draft()[5][1].includes('提示齐全')"));A.ok(run('queue.items.some(x=>x.certificate)'));
 const edits=['但P-017不在批准范围内。','本次授权已暂停执行。','仅适用于P-018。','本批次不在授权范围。','P-017 除外。'];
 for(const t of edits){
   run("var constX=structuredClone(SAMPLES[3]);constX.notes[2].text='客户已书面无条件批准全批让步。'+"+JSON.stringify(t)+";current(constX)");
   A.equal(run('r.code[2]'),'缺',t);A.ok(!run('r.approved'));A.ok(!run("draft()[5][1].includes('提示齐全')"))
 }
}
console.log('Published JS: paired exercise in both orders, deliberate correction, 3 missing records tracked across restore, grant exclusions and D6 OK')
