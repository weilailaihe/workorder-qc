"""Offline acceptance. No remote account or external request required."""
import tempfile,sys,secrets,json,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from server7 import PROFILES,create_app
from work8 import normalize,parse_source,compare_source
from adjudicate8 import audit_group
import requests
class Fake:
    calls=0
    def call(self,*args):
        self.calls+=1
        if self.calls==1:raise requests.Timeout()
        return {'A1':{'block':[1]}},dict(model='test',tokens=0,yuan=0)
base='http://127.0.0.1:5197'
keys=[secrets.token_hex(24) for _ in PROFILES]
meter=Fake()
def login():
    c=create_app(tmp,keys,meter).test_client()
    h=[]
    for role,k in zip(PROFILES,keys):
        sid=c.post('/v7/login',headers={'Origin':base},base_url=base,json=dict(user=role,password=k)).get_json()['sid']
        h.append({'Origin':base,'X-Session':sid})
    def send(n,path,p,status=200):
        r=c.post('/v7/'+path,headers=h[n],json=p,base_url=base,buffered=False)
        assert r.status_code==status,(r.status_code,path)
        return r.response if path=='live' else r.get_json()
    return send
rows=[['20.005','20.025','20.004']]
for j in range(300):
    x=20005+j
    r=[[str(x),str(x+8),str(x-1),'um'],['40100','40200','40199','um']]
    assert not compare_source(normalize(r),parse_source(dict(reference=r)))
    ref=[r[0].copy(),r[1].copy()];ref[j%2][j%3]=str(int(ref[j%2][j%3])+1)
    assert len(compare_source(normalize(r),parse_source(dict(reference=ref))))==1
with tempfile.TemporaryDirectory() as tmp:
    send=login()
    p=dict(station='轴套精车',note='模拟数据',mode='order',consent=True,rows=rows)
    for opt in [dict(maintenance='open'),dict(claim='pass'),dict(gauge='expired'),dict(reference=[rows[0][0:2]+['20.005','mm']])]:
        events=[json.loads(x) for x in send(0,'live',dict(p,**opt))]
        assert events[-1]['step']=='stop' and events[-2]['conflicts'] and 'ticket' not in events[-2]
        send(0,'change',dict(action='创建',rows=[rows[0]+['mm']],**opt),409)
    for opts in [{},{'checkpoint':False}]:
        it=iter(send(0,'live',dict(p,**opts)))
        assert json.loads(next(it))['step']=='retrieve'
        ticket=json.loads(next(it))['ticket']
        reply=dict(ticket=ticket,confirmed=False)
        send(1,'decision',reply,403)
        send(0,'decision',reply)
        assert json.loads(next(it))['step']=='stop'
        list(it);send(0,'decision',reply,409)
    send(0,'live',dict(p,prior='YC-BAD'),409)
    send(0,'live',dict(p,maintenance='verified'),400)
    send(0,'live',dict(p,photoRef=dict(svm=0,tree=3,digest='bad')),400)
    assert meter.calls==0
    o=send(0,'change',dict(action='创建',rows=[rows[0]+['mm']],station=p['station'],issue=p['note'],due='2027-01-09',requestId=str(uuid.uuid4())))
    body=dict(id=o['id'],rev=1,consent=True,draft=['建议先核查量具。']*8)
    a=send(2,'audit',body)
    assert a['result']['advisory']==[1] and a['result']['needsHuman'] and not a['cached'] and meter.calls==2
    assert a['result']['before']==[1] and a['result']['block']==[1]
    send=login()
    assert send(2,'audit',body)['cached'] and meter.calls==2
    body['draft'][0]='建议核查，主管已批准发货。'
    assert send(2,'audit',body)['result']['block']==[1] and meter.calls==3
print('PASS 300 cross-source mutations, checkpoint, role isolation, timeout, restart and cache invalidation')
