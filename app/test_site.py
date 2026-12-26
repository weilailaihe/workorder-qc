import io,json,statistics as st,tempfile,zipfile,collections
from pathlib import Path
from unittest.mock import patch
from app import app
from site_trial import plan,report
from factory_ui import picture
from camera import cv2,np
def read(name):return json.loads(Path(name).read_text(encoding='utf8'))
d=read('external.json');r=d['rows']
assert len(r)==len({x['file'] for x in r})==1800
assert collections.Counter(x['split'] for x in r)==dict(test=1070,cal=355,fit=360,excluded=15)
for x in r:
    assert x['y']==int(x['file'].startswith('Sc_'))
    num=int(x['file'].split('_')[1].split('.')[0])
    if x['split']!='excluded':assert x['split']==('fit' if num<=60 else 'cal' if num<=120 else 'test')
for name,method,entries in [('full','fixed',d['full']),('matched','fixed',d['matched']),('test','local',[d['adapted']]),('cal','local',[d['calibration']])]:
    for expected in entries:
        cohort=[x for x in r if name=='full' or x['split']==('cal' if name=='cal' else 'test')]
        cnt=collections.Counter((x['y'],x[method]>=expected['t']) for x in cohort)
        assert [cnt[k] for k in [(1,1),(1,0),(0,1),(0,0)]]==[expected[k] for k in ['tp','fn','fp','tn']]
print('PASS external 1800 and 1070, frozen and refit matrices')
v=read('speed.json')
assert len(set(v['files']))==30 and len(v['runs'])==20 and len({r['digest'] for r in v['runs']})==1
assert sum(r['first']=='batch' for r in v['runs'])==10
for k in ('single','batch','diff'):assert st.median(r[k] for r in v['runs'])==v['summary'][k]['median']
assert all(abs(r['single']-r['batch']-r['diff'])<.001 for r in v['runs'])
assert sum(r['diff']>0 for r in v['runs'])==v['summary']['wins']
print('PASS 20 paired timing records and consistent orders')
with tempfile.TemporaryDirectory() as td,patch.dict(app.config,TESTING=True,DB=td+'/isolated.db',SERVER_NAME='127.0.0.1:5189'),patch('app.requests.post') as net:
    c=app.test_client()
    def send(p,**d):return c.post(p,data=d,headers={'X-QC':'1'})
    def file(x,name='A.png'):return io.BytesIO(x),name
    assert c.get('/trial').status_code==200
    with zipfile.ZipFile('pairs.zip') as z:a,b=[z.read(r+'1.png') for r in ['P269','P252']]
    wrong=cv2.imencode('.png',cv2.flip(cv2.imdecode(np.frombuffer(a,np.uint8),0),1))[1].tobytes()
    def lot(f,g):return send('/pairs/batch',batch='DEMO',fixture='on',file=[file(f),file(g,'B.png')])
    assert lot(a,a).status_code==409 and lot(a,wrong).status_code==422
    assert not c.get('/api').json['items']
    assert len(lot(a,b).json)==2 and lot(a,b).status_code==409
    assert len(c.get('/api').json['items'])==2
    print('PASS batch all-or-nothing, duplicate photos and duplicate batch')
    def check(x,y,mode='fixture'):
        return send('/trial/check',mode=mode,file=[file(x),file(y,'B.png')],labels=file(b'file,label\nB.png,0\nA.png,1','labels.csv'))
    assert check(a,a).status_code==400 and check(a,b,'strip').status_code==400
    assert check(a,b).json['counts']==dict(tp=1,fp=1,fn=0,tn=0,retake=0)
    assert check(a,wrong).json['counts']['retake']==1
    r=check(picture('linear481.jpg'),picture('oil spots494.jpg'),'strip').json
    assert r['counts']['tp']==1 and r['counts']['fp']==1 and not r['allow_release']
    assert len(c.get('/api').json['items'])==2
    print('PASS blinded metadata matching, no autonomous release or database write')
    def event(op,key='P01',arm=0,**args):
        return c.post('/trial/time',json=dict(trial='SYNTHETIC',op=op,sample=key,arm=arm,**args),headers={'X-QC':'1'})
    with patch('site_trial.now') as clock:
        clock.return_value=1700000000000
        assert event('view').json['summary']==dict(count=0,ready=False)
        assert event('stop').status_code==409
        for k in plan:
            for arm in (0,1):
                assert event('start',k,arm,n=8).status_code==200
                if k=='P01' and arm==0:
                    assert event('start',k,arm,n=8).status_code==409
                    assert event('start',k,1,n=9).status_code==409
                    assert event('view').json['rows'][0]['ended'] is None
                clock.return_value+=60000-10000*arm
                assert event('stop',k,arm).status_code==200
                if k=='P01':assert event('assess',k,arm,missed=0,unsafe=0,reviewer='B').status_code==400
                response=event('assess',k,arm,missed=1-arm,unsafe=int(k=='P30' and arm==1),reviewer='Q')
                assert response.status_code==200
                s=response.json['summary']
                if k!='P30' or not arm:assert not s['ready'] and 'seconds' not in s
        assert s['ready'] and s['new_errors']==['P30'] and s['seconds']==10 and not s['signal']
        assert event('assess','P30',1,missed=0,unsafe=0,reviewer='Q').status_code==409
        assert len(c.get('/trial/export/SYNTHETIC').data.decode('utf-8-sig').splitlines())==61
        assert [sum(v[i]=='A' for v in plan.values()) for i in range(2)]==[15,15]
        from check_trial import check
        raw=c.get('/trial/export/SYNTHETIC').data.decode('utf-8-sig')
        assert check(raw)==s
        for other in (raw.replace(',60.0,',',79.0,',1),raw.splitlines()[0],raw.replace('P02','P01')):
            try:check(other)
            except ValueError:continue
            raise AssertionError('invalid timing export was accepted')
        print('PASS verified full CSV and caught inconsistent durations, missing rows, repeated cases')
        print('PASS simulated clock only, 60 finishes, quality veto, no overwrite, CSV export')
    net.assert_not_called()

