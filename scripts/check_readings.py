"""Offline invariants. Only temporary databases and mocked model responses are used."""
import sys, tempfile, json, os, hashlib, subprocess, base64
from pathlib import Path
from unittest.mock import patch,Mock
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
from reading import truth, MODELS, FORM, parse, judge
import sheet_service as service
import studio as s
def ok(v,msg):
    if not v:raise AssertionError(msg)
    print('PASS',msg)
p=json.loads((root/'docs/readings.json').read_text(encoding='utf8'))
cases=p['cases']
ok(len(cases)==125 and all(x['truth']==truth(i) for i,x in enumerate(cases)),'125 ordered reference sheets match fixed generation seed')
ok(all(c['D']['input_sha']==c['Q']['input_sha']==c['T']['input_sha'] for c in cases),'three inference runs on identical image and prompt')
ok(all(hashlib.sha256(FORM.encode()+base64.b64decode(cases[j]['image'].split(',')[1])).hexdigest()==cases[j]['D']['input_sha'] for j in p['gallery']),'gallery images match request fingerprints')
allrows=[]
low=p['stress']
assert len(low)==25 and all(x['truth']==truth(125+i) for i,x in enumerate(low))
flagged=[(x['n'],k) for x in low for k,*v in x['truth'] if v[2]!='?' and judge(parse(x['D']['out']).get(k),parse(x['Q']['out']).get(k))=='核']
ok(flagged==[(125,'M01'),(133,'M01'),(148,'M03')],'three divergent readings held on 25 additional low-resolution sheets')
for c in cases:
    views=[parse(c[m]['out']) for m in 'DQT']
    for key,*vals in c['truth']:
        d,q,t=[v.get(key,['!']*4) for v in views]
        allrows.append([vals[-1],d[-1],q[-1],t[-1],judge(d,q)])
ok(Counter(x[0] for x in allrows)==dict(外=331,边=154,内=443,缺=72),'1000 points, including 154 equalities and 72 missing measurements')
ok([sum(x[k]=='外' and x[0]=='外' for x in allrows) for k in (1,2,3,4)]==[285,252,p['stats']['Tout'],331],'exceedance detection recomputed independently')
ok(sum(x[1]==x[2]=='内' and x[0]=='外' for x in allrows)==16,'16 joint misses by both standard modes')
ok(all(x[4]==('核' if x[0]=='缺' else x[0]) for x in allrows),'all blank readings held and other reference decisions matched')
ok(len(p['photos'])==94 and [sum(x['y']==1 and x[m]['out']['label']=='有' for x in p['photos']) for m in 'DQ']==[60,56] and not any(x[m]['out']['label']=='有' for x in p['photos'] if not x['y'] for m in 'DQ'),'paired metal defect challenge with abstention preserved')
code=r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
for(let f of ['qc','reader'])vm.runInThisContext(fs.readFileSync(f+'.js','utf8'));
const p=JSON.parse(fs.readFileSync('readings.json','utf8'));
let out=[];
for(let c of p.cases)for(let i=0;i<8;i++)out.push(Reader.compare(c,i).result);
let c=p.cases[9];assert.equal(Reader.compare(c,1).r.delta,'0.001');
c.Q.out[1][3]='20.005';assert.equal(Reader.compare(c,1).result,'核');
c.Q.out.push(c.Q.out[0]);assert.equal(Reader.compare(c,0).result,'核');
process.stdout.write(JSON.stringify(out));
"""
v=json.loads(subprocess.check_output(['node','-e',code],cwd=root/'docs'))
ok(v==[x[-1] for x in allrows],'browser and Python agree, duplicate and conflicting readings held')
with tempfile.TemporaryDirectory() as td,patch.dict(os.environ,QC_ALLOW_AI='1',OPC_KEY='test-only',OPC_URL=s.MAIN):
    s.app.config.update(DB=td+'/tmp.db',TESTING=True)
    s.calls.clear()
    url='http://127.0.0.1:5191'
    def req(action,role,args):
        with s.app.test_client() as client:
            return client.post('/studio-api/'+action,base_url=url,json=args,headers={'Origin':url,'X-Role-Key':s.keys[role]})
    with patch.object(service.requests,'post') as gw:
        args=dict(image=cases[9]['image'],consent=True)
        ok(req('scan',1,args).status_code==403 and req('scan',0,{**args,'consent':False}).status_code==400 and not gw.called,'image consent and inspection role enforced')
        def resp(model):
            x=cases[9][model]
            return Mock(status_code=200,json=lambda:dict(id=x['tail'],usage=dict(prompt_tokens=12,completion_tokens=9),choices=[dict(finish_reason='stop',message=dict(content=json.dumps(x['out'])))]))
        gw.side_effect=[resp('D'),resp('Q')]
        r=req('scan',0,args)
        ok(r.status_code==200 and gw.call_count==2 and req('scan',0,args).status_code==429,'two opt-in requests counted against the shared quota')
    row=dict(name='模拟表 YC-009 / M02 · 原答 区间内、区间内',lo='20.005',hi='20.045',value='20.004',out=True,border=False,delta='0.001',kind='低于下限')
    def submit(code,phase,note):
        d=dict(owner='test',rows=[row],focus=row,photo=None,kb=[],sample=False,proof=note)
        return req('step',phase,dict(ticket=code,version=phase,data=d,gauge=dict(type="外径千分尺",res="1",u="2",cal="有效"))).status_code
    for i,(x,msg) in enumerate([('20.004','仍然超差，继续隔离'),('20.005','触及边界，继续复测'),('20.020','复测在区间内，待主管确认')]):
        t='T'+str(i)
        note='量具 G-12 / 复测 '+x+' mm，'+msg+'。模拟记录已核对量具和检验批次'
        assert submit(t,0,'')==200
        assert submit(t,1,'只有字数足够但未给读数')==400
        assert submit(t,1,note.replace(msg,'已经判定合格'))==400
        assert submit(t,1,note)==200
        ok(submit(t,2,note)==(200 if i==2 else 409),'numeric evidence and supervisor transition '+x)

