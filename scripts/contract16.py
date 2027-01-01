"""Offline contract tests. Mock transport and invented data only."""
import os,tempfile,sys,json,secrets,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from server7 import PROFILES,create_app
from gateways import MAIN
from contest16 import MODEL,question,combine,decode_claims,evidence,MAX_OUT
from flow5 import Stop
from meter7 import Meter
from work7 import normalize

def validate(passed,thunk):
    try:thunk()
    except (Stop,ValueError,TypeError):return
    raise AssertionError(passed)

def fake_obj(prompt):
    lines=json.loads(prompt.splitlines()[-1])['draft']
    return {k:'U|测试替身' if k.startswith('D4.') else 'P' for k in lines}

class Stub:
    status_code=200
    def __init__(self,d):self.o=d
    def json(self):return self.o
def catalogue(*args,**kwargs):
    assert args[0]=='https://opencsg.com/aigateway/v1/models' and kwargs['allow_redirects'] is False
    p=dict(input_token_price=dict(currency='CNY',price_per_million=1.1),output_token_price=dict(currency='CNY',price_per_million=4.4))
    return Stub(dict(data=[dict(id=MODEL,metadata=dict(pricing=p))]))
def response(*args,**kwargs):
    assert args[0]==MAIN and kwargs['allow_redirects'] is False
    req=kwargs['json']
    assert req['model']==MODEL and req['max_tokens']==MAX_OUT
    msg=req['messages'][0]['content']
    assert '模拟编号' not in msg and '测试工位' not in msg
    return Stub(dict(model=MODEL.split('/')[1],id='simulated',usage=dict(prompt_tokens=280,completion_tokens=118,total_tokens=398),
              choices=[dict(finish_reason='stop',message=dict(content=json.dumps(fake_obj(msg))))]))

def order():
    rows=[['20.005','20.025','20.004'],['20.005','20.025','20.025'],['20.005','20.025','20.021']]
    d=['质量与工艺将共同复核。','首件在下限。','暂扣，全数复检。','有一条斜纹，想知道原因。','需要时再调整夹具。','等复测单。','考虑给下一班交底。','先不结案。']
    return rows,d

def client(tmp,app,keys):
    origin='http://127.0.0.1:5197'
    c=app.test_client();headers=[]
    for i,user in enumerate(PROFILES):
        info=c.post('/v7/login',headers={'Origin':origin},base_url=origin,json=dict(user=user,password=keys[i])).get_json()
        assert info['contest'] and info['online']==(i==2)
        headers.append({'Origin':origin,'X-Session':info['sid']})
    def post(i,url,data,expected=200):
        r=c.post('/v7/'+url,headers=headers[i],base_url=origin,json=data)
        assert r.status_code==expected,(r.status_code,r.get_json())
        return r.get_json()
    rows,d=order()
    a=post(0,'change',dict(action='创建',rows=[r+['mm']for r in rows],station='测试工位',issue='模拟编号',due='2027-01-04',requestId=str(uuid.uuid4())))
    body=dict(id=a['id'],draft=d,rev=1,contest=True,consent=True)
    return post,body,lambda:c.get('/v7/orders',headers=headers[2],base_url=origin).get_json()==[a]

def run():
    rows,d=order();msg=question(rows,d);obj=fake_obj(msg)
    assert obj and not any(k.startswith('D2.') for k in obj)
    z=combine(rows,d,obj)
    assert z['needsHuman'] and not z['release'] and len(z['items'])==8 and 2 in z['program']
    assert all(x['quote'] in d[x['section']-1] for x in z['items'])
    echo=dict(source=['R|首件低于下限','P','P'],retest=['P','P'],draft=obj)
    check=combine(rows,d,echo)
    assert check['items']==z['items'] and check['evidenceEcho']['source']==['R','P','P']
    for malformed in [dict(echo,retest=[]),dict(echo,draft={}),dict(echo,source=['P','P','放行']),dict(echo,other=True)]:
        validate('unknown wrapper',lambda:combine(rows,d,malformed))
    key=next(iter(obj))
    for i,case in enumerate([None,[],{},dict(obj,D99=['R',1,'错段']),dict(obj,**{key:['R',0,'错位']}),dict(obj,**{key:['R',True,'错位']}),dict(obj,**{key:['X',1,'错码']}),dict(obj,**{key:['R',100,'越界']})]):
        validate(i,lambda:combine(rows,d,case))
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,dict(OPC_URL=MAIN,OPC_KEY=secrets.token_urlsafe(24),QC_PROFILE='contest',QC_ALLOW_AI='1',QC_CAP='0.2',QC_TRIAL_LOCAL='0')),patch('meter7.requests.get',side_effect=catalogue),patch('meter7.requests.post',side_effect=response) as mock:
        keys=[secrets.token_urlsafe(18) for _ in PROFILES]
        app=create_app(tmp,keys)
        post,b,unchanged=client(tmp,app,keys)
        for i in [0,1]:post(i,'audit',b,403)
        post(2,'audit',dict(b,rev=2),409)
        post(2,'audit',dict(b,consent=False),403)
        post(2,'audit',dict(b,contest=False),409)
        post(0,'live',{'consent':True},409)
        post(0,'sheet16',{'mode':'assisted','consent':True},409)
        assert not mock.called
        z=post(2,'audit',b)
        assert z['contest'] and not z['cached'] and z['result']['needsHuman'] and 2 in z['result']['followUp']
        assert post(2,'audit',b)['cached'] and mock.call_count==1 and unchanged()
        post(2,'audit',dict(b,localOnly=True,evidencePreview=True))
        assert mock.call_count==1
        m=Meter(Path(tmp)/'probe.db',0.001,{'live':0.001})
        validate('old model',lambda:m.call('demo','live','D',msg))
        validate('budget',lambda:m.contest('demo',msg,MAX_OUT))
        with patch('meter7.requests.get',return_value=Stub(dict(data=[dict(id=MODEL),dict(id='other')]))):
            validate('broad key',lambda:m.contest('demo',msg,MAX_OUT))
        assert mock.call_count==1
        m=Meter(Path(tmp)/'failure.db',.2,{'live':.2})
        failed=Stub({});failed.status_code=402
        with patch('meter7.requests.post',return_value=failed) as blocked:
            for _ in range(2):validate('402',lambda:m.contest('demo',msg,MAX_OUT))
            assert blocked.call_count==1 and m.pause.is_set()
    print('PASS: contest projection, line anchors, scope, consent, role, local-only, budget, cache, stale, 402, no mutation')
if __name__=='__main__':run()
