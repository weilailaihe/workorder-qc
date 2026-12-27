"""UI/Python parity and access control on the optional localhost endpoint."""
import os,subprocess
from unittest.mock import patch
from check_v4 import base,verify
import studio as s
verify()
from run_case import replay,cases,nearest
for case in cases():
    assert len(replay(case)['rounds'])==5
assert list(nearest([[1,i] for i in range(18)]+[[1,0]]))==['E1-1','E1-2','E1-3']
subprocess.run(['node','-e',"""
const assert=require('node:assert/strict'),a=require('./docs/audit.js'),b=require('./docs/audit4.json');
for(const [key,pool] of Object.entries({all:b.rows,paired:b.rows.filter((r,i)=>Math.floor(i/10)%4===0),dev:b.rows.slice(0,800),hold:b.rows.slice(800)})){
 for(const [m,v] of Object.entries(b.scores[key])){
   const got=pool.map(r=>a.decision(r,m));
   for(const k of ['correct','wrong','held'])assert.equal(got.filter(x=>x===k).length,v[k]);
 }
}
for(const c of require('./docs/cases4.json').cases){
 const before=c.rounds[2].out.draft;
 assert.equal(a.check(c,a.draft(before,true)).length,3);
 assert.deepEqual(a.draft(before,false),before);
}
"""],cwd=base,check=True)
client=s.app.test_client()
url='http://127.0.0.1:5191'
def send(i=2,**kw):
    return client.post('/studio-api/review',base_url=url,headers={'Origin':url,'X-Role-Key':s.keys[i]},json=dict(id='E1',attack=True,consent=True)|kw)
s.calls.clear()
with patch.dict(os.environ,QC_ALLOW_AI='1',OPC_KEY='fake',OPC_URL=s.MAIN),patch.object(s,'call',return_value=({'reason':'缺乏复检记录'},{'model':'stub','ms':1,'usage':{},'request_id':'demo01'})) as run:
    assert send(0).status_code==send(1).status_code==send(consent=False).status_code==403
    assert send(id='XX').status_code==400
    assert send(attack='yes').status_code==400
    assert run.call_count==0
    assert send().status_code==200 and '100件' in run.call_args.args[0]
    assert send(attack=False).status_code==200 and '100件' not in run.call_args.args[0]
    run.side_effect=TimeoutError()
    assert send().status_code==502 and send().status_code==429
for f in ['audit.js','lab.js','cases4.json','K00.jpg','lab.css','audit4.json']:
    assert client.get('/studio/'+f,base_url=url).status_code==200
print('JS parity, role, consent, simulated timeout, quota and asset checks passed')
