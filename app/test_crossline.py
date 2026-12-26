import json,collections,copy,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from field_check_time import audit
d=json.loads(Path('crossline.json').read_text())
r=d['rows']
assert len(r)==len({(x['kind'],x['file']) for x in r})==1360
assert collections.Counter(x['split'] for x in r)==dict(fit=268,cal=269,test=814,excluded=9)
assert all(x['y']==int(x['kind']=='surface scratch') for x in r)
for key,subset,score,counts in [('all',r,'fixed',(96,38,107,1119)),('test',[x for x in r if x['split']=='test'],'fixed',(68,13,55,678)),('refit',[x for x in r if x['split']=='test'],'local',(80,1,7,726))]:
    t=d[key]['t']
    c=collections.Counter((x['y'],x[score]>=t) for x in subset)
    assert (c[1,True],c[1,False],c[0,True],c[0,False])==counts==tuple(d[key][k] for k in ('tp','fn','fp','tn'))
    print('PASS X-SDD recompute',key,counts)
assert [x['file'] for x in subset if x['y'] and x['local']<t]==['4094.jpg']
assert '4094.jpg' in Path('trial.html').read_text(encoding='utf8')
cal=[x for x in r if x['split']=='cal' and x['y']]
t0=max(i/100 for i in range(101) if sum(x['fixed']>=i/100 for x in cal)/len(cal)>=.95)
assert t0==.16 and sum(x['fixed']>=t0 for x in subset)==436 and sum(x['fixed']>=t0 and x['y'] for x in subset)==81
print('PASS threshold-only calibration 81 TP and 355 FP')
js=Path('field.html').read_text(encoding='utf-8-sig').split('<script>')[1].split('</script>')[0]
# Exercise page event handlers with synthetic clocks and DOM, never write human test logs.
shim="""
const elements={},document={getElementById(id){return elements[id]??={reset(){},replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}},addEventListener(){}},window={scrollTo(){}}
let now=100000
const performance={now:()=>now}, Date={now:()=>now}
"""
exercise="""
;(async()=>{
const src=JSON.parse(require('fs').readFileSync(0,'utf8')),logs=[];
for(let operator of ['A','B']){
 $('run').value='SIM';$('who').value=operator;$('files').files=src.map(([name,raw])=>({name,size:raw.length,text:async()=>raw}))
 await $('load').onclick();if($('err').textContent)throw Error($('err').textContent)
 for(let i=0;i<30;i++){
   $('go').onclick();let c=cases[i];if(!c.auto)fill(c.rows).forEach((a,j)=>$(keys[j]).value=a)
   now+=c.auto?6000:12000;$('answer').onsubmit({preventDefault(){}});if(records.length!==i+1)throw Error('submit')
 }
 logs.push({version:1,who,run,records})
}
process.stdout.write(JSON.stringify(logs))
})().catch(e=>{console.error(e);process.exit(1)})
"""
with TemporaryDirectory() as td:
    files=[]
    for n in range(1,31):
        name=f'P{n:02d}.csv'
        extra=['20.050001','19.900000','20.05','20.03','19.95'][n%5]
        raw=f'序号,下限mm,上限mm,实测mm\nK{n},19.95,20.05,{extra}\nS,19.95,20.05,{extra}\nT,19.95,20.05,20.0\n'
        Path(td,name).write_text(raw,encoding='utf-8-sig');files.append((name,raw))
    logs=json.loads(subprocess.check_output(['node','-e',shim+js+exercise],input=json.dumps(files).encode(),timeout=15))
    res=audit(td,logs)
    assert res['逐单节省中位秒']==6 and res['质量']['预填']['错单']==0 and '信号' in res['判读']
    print('PASS synthetic JS 60 events + independent Python CSV audit')
    for key,v in [('sha','X'),('wall',0),('id','P02'),('auto',False),('ans',[])]:
        bad=copy.deepcopy(logs);bad[0]['records'][0][key]=v
        try:audit(td,bad)
        except ValueError:continue
        raise AssertionError(key)
    bad=copy.deepcopy(logs);bad[0]['records'].pop()
    try:audit(td,bad)
    except ValueError:pass
    else:raise AssertionError()
    print('PASS missing record, wrong source, timestamps, order, role and blanks rejected')
    logs[0]['records'][0]['ans'][5]='常规复核'
    s=audit(td,logs)
    assert s['预填漏隔离']==['P01'] and '复盘' in s['判读']
    print('PASS missed isolation blocks speed claim')

