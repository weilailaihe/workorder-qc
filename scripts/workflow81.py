"""Sixty deterministic full-stack cases with mock provider outputs and actual SQLite workflow."""
from pathlib import Path
import os,sys,tempfile,secrets,json,base64,uuid,time,random,hashlib
import requests
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from server7 import create_app,PROFILES
from forms8 import make,ORDERS,MORE
from protocol72 import complete
from flow5 import Stop
from collections import Counter
from auditor81 import audit_group
from repair81 import guarded
class Simulator:
    def call(self,job,group,m,p,limit,image=None):
        if image:phase='image'+m
        elif '作为检验员' in p:phase='intake'
        elif '作为工程师' in p:phase='analysis'
        elif '作为报告起草人' in p:phase='writer'
        elif '独立审核。仅标记' in p:phase='review'
        else:phase='second'
        self.calls[phase]+=1
        if self.calls[phase]==1 and self.fault==phase:
            if phase in ('intake','writer','review'):return {},dict(model='fixture',tokens=0,yuan=0)
            raise requests.ReadTimeout()
        data={'intake':dict(missing='校准凭证',check='测点原件',refs=[]),
        'analysis':dict(tests=[[j,'定位偏差待查','若换工装后仍偏则继续排查'] for j in self.points],common='同件比对',counter='漂移方向不同'),
        'writer':dict(draft=['待现场核实']*8),'review':dict(block=[],reason='待主管复核'),
        'second':dict(A1=dict(block=[]))}
        return (self.answer if image else data[phase]),dict(model='fixture',tokens=0,yuan=0)
def run():
    sim=Simulator()
    base='http://127.0.0.1:5197'
    keys=[secrets.token_urlsafe(20) for _ in PROFILES]
    font=next(p for p in ['C:/Windows/Fonts/arial.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'] if Path(p).exists())
    rng=random.Random(81411);records=[]
    with tempfile.TemporaryDirectory() as tmp:
        c=create_app(tmp,keys,sim).test_client()
        headers=[]
        for u,k in zip(PROFILES,keys):
            sid=c.post('/v7/login',base_url=base,headers={'Origin':base},json=dict(user=u,password=k)).get_json()['sid']
            headers.append({'Origin':base,'X-Session':sid})
        def post(n,path,p,code=200):
            res=c.post('/v7/'+path,base_url=base,headers=headers[n],json=p,buffered=False)
            assert res.status_code==code,(path,res.status_code,res.get_json())
            return res.response if path=='live' else res.get_json()
        previous=None
        for i in range(60):
            serial='S'+str(8300+i);order=ORDERS[i%8];unit='um' if i%2 else 'mm'
            raw=[];rows=[]
            for j in range(4):
                x=rng.randrange(13000,81000);v=[x+8,x-13,x,x+11][(i+j)%4]
                raw.append(dict(N=x,L=x-12,H=x+8,X=v))
                rows.append([f'{u/1000:.3f}' for u in (x-12,x+8,v)])
            fmt=lambda n:str(n) if unit=='um' else f'{n/1000:.3f}'
            sim.answer={serial:[unit]+[' '.join(fmt(r[k]) for k in order) for r in raw]}
            sim.points=[j+1 for j,r in enumerate(raw) if r['X']!=r['N']]
            conflict=i%3==2
            sim.calls=Counter();sim.fault=None if conflict else ['imageD','imageQ','intake','analysis','writer','review','second',None][len([r for r in records if r['closed']])%8]
            station=MORE[i%12][0]
            src=dict(claim='unknown',gauge='valid',maintenance='verified',serviceId='SIM-'+serial,
              photoRef=dict(digest=hashlib.sha256(('fixture-'+serial).encode()).hexdigest(),tree=1,svm=2))
            if previous:src['prior']=previous
            if conflict:
                k=i//3%4
                if k==0:src['gauge']='expired'
                if k==1:src['maintenance']='open'
                if k==2:src['claim']='pass'
                if k==3:
                    src['reference']=[r+['mm'] for r in rows]
                    src['reference'][2][2]=f"{(raw[2]['X']+1)/1000:.3f}"
            p=dict(consent=True,station=station,note='模拟多资料工单',serial=serial,mode='sheet',order=order,**src)
            pic=make(p,dict(raw=raw,unit=unit),font)
            p['image']='data:image/png;base64,'+base64.b64encode(pic).decode()
            stages=[]
            for line in post(0,'live',p):
                t=json.loads(line);stages.append(t)
                if t.get('ticket'):
                    assert not conflict and rows==t['rows']
                    post(0,'decision',dict(ticket=t['ticket'],confirmed=True))
            if conflict:
                assert stages[-1]['step']=='stop' and stages[-2]['conflicts']
                assert not any(e.get('ticket') or e.get('draftId') for e in stages)
            else:
                assert stages[-1]['step']=='ready',(i,stages[-1])
                a=post(0,'change',dict(action='创建',rows=[r+['mm'] for r in rows],station=station,issue=p['note'],draftId=stages[-1]['draftId'],requestId=str(uuid.uuid4()),due='2027-01-08',**src))
                assert a['source']['photoRef']['manual'] and a['source']['serviceId']==src['serviceId']
                before=sim.calls.copy()
                draft=['待核实']*7+['已批准发货。']
                loc=post(2,'audit',dict(localOnly=True,id=a['id'],rev=a['rev'],draft=draft))
                assert loc['local']==[8] and sim.calls==before
                steps=list(complete(a,post,time.monotonic()))
                assert steps[0]['result']['complete'] and steps[-1]['step']=='closed'
                previous=a['id']
                if sim.fault:assert sim.calls[sim.fault]==2,(i,sim.calls)
            records.append(dict(id=serial,closed=not conflict,fault=sim.fault,counts=dict(sim.calls)))
    return records
if __name__=='__main__':
    result=run()
    print('PASS',len(result),sum(r['closed'] for r in result),sum(bool(r['fault']) for r in result))
    p=Path(__file__).resolve().parents[1]/'docs'/'workflow81.json'
    if '--write' in sys.argv:p.write_text(json.dumps(result,separators=(',',':')),'utf8')
    else:assert result==json.loads(p.read_bytes())
