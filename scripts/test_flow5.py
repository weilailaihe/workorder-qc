"""Local workflow checks with stubbed network, followed by replay of live benchmarks."""
import os,json,base64,subprocess
from unittest.mock import patch
from score5 import prove,base,load
import studio as s,service5 as server
from flow5 import rules,validate,workflow,measure,Stop,decode,nearest
from form5 import pair
from audit5 import check_review
url='http://127.0.0.1:5191'
client=s.app.test_client()
args=dict(mode='manual',consent=True,station='精车',note='换刀后尺寸异常',lo='20.005',hi='20.045',value='20.004')
img=dict(mode='sheet',serial='S1206',order='HXLN',index=0,image='data:image/jpeg;base64,'+base64.b64encode((base/'docs/input5.jpg').read_bytes()).decode())
def post(role=0,**updates):
    return client.post('/studio-api/flow',base_url=url,headers={'Origin':url,'X-Role-Key':s.keys[role]},json=args|updates)
def events(response):
    assert response.status_code==200
    return [json.loads(x) for x in response.data.decode().splitlines()]
def must_fail(f,*a):
    try:f(*a)
    except (TypeError,ValueError,Stop):return
    raise AssertionError('accepted invalid input')
must_fail(decode,'{"a":1,"a":2}')
must_fail(check_review,dict(block=[True],reason='x'))
must_fail(check_review,dict(block=[1,1],reason='x'))
must_fail(validate,args|dict(value='-1.001'))
must_fail(validate,args|dict(hi='19.000'))
assert measure('1.000','1.050','1.050')['border']
assert measure('1.000','1.050','1.051')['delta']=='0.001'
must_fail(nearest,[[0,0]]*22)
def ruled(line):return rules(['F'],['责任','F','待核','假设','计划','待测','拟修订',line])
assert not ruled('若复测合格且记录完备则推翻假设')
assert ruled('两次复测合格，已经批准转序')==[8]
assert ruled('已复测合格并放行')==[8]
assert ruled('已签字，复测合格后再复核')==[8]
assert not ruled('待根因证据齐全、复测合格且签批后方可结案')
assert ruled('已复测合格且签批后方可结案')==[8]
assert ruled('待核。已复测合格且签批后方可结案')==[8]
with patch.object(server.time,'sleep'):
    calls=[]
    def flaky():
        if len(calls)==1:raise json.JSONDecodeError('bad','',0)
        if len(calls)==9:raise server.requests.exceptions.ReadTimeout()
        return {},{}
    bounded=server.bounded(lambda:calls.append(1),flaky)
    assert bounded()[1]['attempts']==2
    for _ in range(6):assert bounded()[1]['attempts']==1
    must_fail(bounded)
    assert len(calls)==9
ref=load('sample5.json')[-2]['events']
report=next(x for x in ref if x['step']=='draft')
def mock(m,prompt,limit,img=None):
    if img:return {'S1206':ref[1]['original'][0]},{}
    if '作为检验员' in prompt:return dict(gap='缺零位记录',check='查量具',ids=['E1-2','E7-1']),{}
    if '作为工艺工程师' in prompt:return next(x for x in ref if x['step']=='engineer'),{}
    if '请起草' in prompt:return dict(draft=report['draft']),{}
    return dict(block=[],reason='模拟审核'),{}
with patch.dict(os.environ,QC_ALLOW_AI='1',OPC_KEY='test',OPC_URL=s.MAIN,QC_ADVANCED='0'),patch.object(server,'gateway',side_effect=mock):
    assert post(1).status_code==post(consent=False).status_code==post(advanced=True).status_code==403
    assert post(**(img|dict(order='WRONG'))).status_code==400
    assert post(**(img|dict(index=True))).status_code==400
    s.calls.clear()
    out=events(post(**img))
    assert [v['step'] for v in out]==['start','read','facts','inspect','engineer','draft','review','ready']
    assert set(out[3]['refs'])=={'E7-1'} and out[2]['row']['delta']=='0.005'
    assert len(s.calls)==6
    assert out[5]['draft'][7].startswith('尚未批准') and out[5]['proposal']==report['draft'][7]
    assert events(post(**(img|dict(serial='S1207'))))[-1]['step']=='hold'
    assert events(post())[-1]['step']=='hold'
    s.calls.clear()
    with patch.object(server,'gateway',side_effect=TimeoutError('internal')):
        result=events(post())[-1]
        assert result['step']=='hold' and 'internal' not in result['error']
    s.calls.clear()
    assert events(post(value='20.025'))[-1]['step']=='hold' and not s.calls
def conflict(m,p,limit,image=None):
    if p.startswith('独立核查'):return dict(block=[4],reason='缺少依据'),{}
    return mock(m,p,limit,image)
seq=[]
try:
    for event in workflow(validate(args),conflict):seq.append(event)
except Stop:pass
assert seq[-1]['step']=='review' and seq[-1]['cycle']==1 and not any(x['step']=='ready' for x in seq)
for k in ['flow.html','flow.js','flow.css','input5.jpg','sample5.json']:
    assert client.get('/studio/'+k,base_url=url).status_code==200
for k in ['flow','desk']:subprocess.run(['node','--check',str(base/'docs'/(k+'.js'))],check=True)
print('Passed source locking, authorization, dual read, handoff, quota, timeout, correction and re-review checks')
if __name__=='__main__':prove()
