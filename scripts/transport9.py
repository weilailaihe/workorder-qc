"""Recreate network failures around a saved inspection. Never calls the network."""
from pathlib import Path
import sys,hashlib,tempfile,requests,json,uuid,secrets,base64,time
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'app'))
from server7 import create_app,PROFILES
from workflow81 import Simulator,Counter
from protocol72 import complete
class Fault(Simulator):
    fail=None
    def call(self,job,group,m,p,limit,image=None):
        if self.fail:raise self.fail()
        return super().call(job,group,m,p,limit,image)
def run(ocr=False):
    history=json.loads((R/'docs/records8.json').read_bytes())
    src=Fault();src.calls=Counter();src.fault=None
    base='http://127.0.0.1:5197'
    with tempfile.TemporaryDirectory() as tmp:
        keys=[secrets.token_urlsafe(23) for role in PROFILES]
        c=create_app(tmp,keys,src).test_client()
        h=[]
        for k,u in zip(keys,PROFILES):
            login=c.post('/v7/login',headers={'Origin':base},base_url=base,json=dict(user=u,password=k))
            h.append({'Origin':base,'X-Session':login.get_json()['sid']})
        def post(role,route,data,code=200):
            res=c.post('/v7/'+route,headers=h[role],base_url=base,json=data,buffered=False)
            assert res.status_code==code,(route,res.status_code,res.get_json())
            if route=='live':return map(json.loads,res.response)
            return res.get_json()
        if ocr:
            for k in range(5):
                b=dict(image=base64.b64encode((R/f'docs/probe9-{k}.jpg').read_bytes()).decode())
                post(2,'photo9',b,403)
                got=post(0,'photo9',b)
                frozen=json.loads((R/'docs/hold9.json').read_bytes())[k]
                assert hashlib.sha256(base64.b64decode(b['image'])).hexdigest()==frozen['sha256']
                assert got['rows']==frozen['expected'] if got['rows'] else not frozen['read']
                if frozen['kind']==3:assert not got['rows']
            post(0,'photo9',dict(image='not_an_image'),400)
        for case,events,error in [('S6028',history['back']['18'],requests.exceptions.SSLError),('S6043',history['form'][33],requests.ReadTimeout)]:
            rows=events[2]['rows']
            src.points=[i+1 for i,v in enumerate(events[2]['decision']) if v['code']!='N']
            data=dict(mode='order',rows=rows,consent=True,station='复核',note=case)
            it=post(0,'live',data)
            assert next(it)['step']=='retrieve'
            event=next(it)
            assert event['rows']==rows
            post(0,'decision',dict(ticket=event['ticket'],confirmed=True))
            rest=list(it);assert rest[-1]['step']=='ready'
            payload=dict(action='创建',station='复核',rows=[r+['mm'] for r in rows],issue=case,due='2027-01-08',draftId=rest[-1]['draftId'],requestId=str(uuid.uuid4()))
            a=post(0,'change',payload)
            src.fail=error
            result=list(complete(a,post,time.monotonic()))
            assert len(result)==1 and result[0]['step']=='audit_pending' and result[0]['faults']
            assert post(0,'change',payload)==a and a['rev']==1
            src.fail=None
            ok=list(complete(a,post,time.monotonic()))
            assert ok[0]['result']['complete'] and ok[-1]['step']=='closed'
            print(case,result[0],ok[-1]['actions'])
if __name__=='__main__':run('--ocr' in sys.argv)
