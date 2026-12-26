"""Independently reconstruct recorded rankings and validate UI, evidence and order boundaries."""
import json,os,math,tempfile,copy,io,contextlib,re
from pathlib import Path
from unittest.mock import patch
from collections import Counter,defaultdict
os.environ['QC_TRIAL_LOCAL']='1'
from check_binding import read,check
def ok(t):
    print('PASS',t)
import station,transfer_ui,app
raws=read('cnc-features.json')+read('cnc-extra.json')
assert len(raws)==len({x['hash'] for x in raws})==1702 and sum(r['y'] for r in raws)==70
assert len({x['id'] for x in raws})==1702 and all(len(x['x'])==228 for x in raws)
tree=read('cnc-tree.json')
assert tree['sha']=='d60581d6a3ab6015dcc5488c3d76112bb8e1bcb1'
assert {f"data/{x['m']}/{x['op']}/{x['id']}" for x in raws}=={i['path'] for i in tree['tree'] if i['path'].endswith('.h5')}
ok('1702 unique signals match pinned Bosch repository manifest')
with tempfile.TemporaryDirectory() as td:
    for f in ['cnc-features.json','cnc-extra.json']:
        Path(td,f).write_bytes(Path(f).read_bytes())
    for ix,name in enumerate(['station.json','station-extra.json']):
        d=read(name);rows=d['rows'];assert d['excluded']==0
        with patch.object(station,'root',Path(td)),contextlib.redirect_stdout(io.StringIO()):
            station.run(bool(ix))
        new=read(Path(td,name))
        assert new['metrics']==d['metrics']
        for a,b in zip(new['rows'],rows,strict=True):
            assert a['key']==b['key'] and all(abs(a[k]-b[k])<1e-9 for k in ['ai','base']+([] if a['ref'] else ['rel']))
            assert all(a[k]==b[k] for k in a if k.endswith(('Rank','Top')))
        ok(name+' full retraining from features reproduces sample scores and ranks')
        assert len(rows)==[684,1018][ix] and sum(x['ref'] for x in rows)==[150,290][ix]
        for method,n in zip(['base','ai','fixed','rel'],[[24,30,30,34],[14,28,26,29]][ix]):
            counts=defaultdict(list)
            for r in rows:
                if method in ('rel','fixed') and r['ref']:continue
                counts[r['m'],r['op']].append(r)
            tp=total=0
            for a in counts.values():
                k=(len(a)+4)//5
                a.sort(key=lambda x:(-x['ai' if method=='fixed' else method],x['key']))
                assert all(x[method+'Rank']==i+1 and x[method+'Top']==(i<k) for i,x in enumerate(a))
                total+=k;tp+=sum(x['y'] for x in a[:k])
            assert tp==n and total==[[143,113],[215,157]][ix][int(method in ('rel','fixed'))]
        ok(name+' queue budgets, references, missed anomaly counts')
for k,a in read('visual-transfer.json').items():
    assert len(a['rows'])==a['n']
    for mode in ('other','site','mix'):
        r=a[mode]
        data=sorted(a['rows'],key=lambda x:-x[mode])
        assert sum(i['y'] for i in data[:r['queue']])==r['found']
        assert data[r['queue']-1][mode]>data[r['queue']][mode]
        assert [sum(i[mode]>=r['t'] and i['y']==j for i in data) for j in (1,0)]==[r['tp'],r['fp']]
    ok(k+' independent threshold and fixed worklist check')
d=read('platform-main.json');score=check(d);assert score['tokens']==492 and not score['usage_match'] and score['official_acceptance'] is None
u=[dict(project='TEST',request_tail=x['request_id'],model=x['model'],endpoint=x['endpoint'],tokens=x['usage']['total_tokens'],time=x['time']) for x in d['records']]
assert check(d,u)['usage_match'] and check(d,u)['official_acceptance'] is None
for f,value in [('model','invalid'),('request_tail','miss'),('tokens',0),('endpoint','https://other.invalid'),('project','other'),('time','2024-05-12T01:01:01+08:00')]:
    try:check(d,[u[0],u[1]|{f:value}])
    except ValueError:pass
    else:raise AssertionError(f)
ok('main technical proof, six negative checks, no inferred organizer endorsement')
assert transfer_ui.build()==Path('transfer.html').read_text(encoding='utf8')
with tempfile.TemporaryDirectory() as td,patch.dict(app.app.config,DB=td+'/test.db',SERVER_NAME='127.0.0.1:5189',TESTING=True):
    c=app.app.test_client()
    assert c.get('/transfer').status_code==200
    def post(url,**kw):return c.post(url,headers={'X-QC':'1'},data=kw)
    url='/transfer/order/9f8e3a3c54?cal=1'
    r=post(url).json
    assert r['demo'] and r['kind']=='待复核' and '第 16 位' in r['note'] and '队列' in r['note']
    assert post(url).json['id']==r['id'] and post('/transfer/order/none').status_code==404
    idurl='/api/'+str(r['id'])
    assert post(idurl,owner='测试',due='2027-01-04',proof='test',done='on').status_code==400
    for kind,code in [('划伤',400),('过程振动异常',200)]:
        assert post(idurl+'/review',who='测试',why='公开数据人工核对',kind=kind).status_code==code
    ok('public case to demo order, idempotent creation, mandatory process review')

