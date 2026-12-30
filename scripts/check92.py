"""Run offline integration checks on a temporary ledger. No API keys or remote clients."""
from pathlib import Path
import tempfile,sys,json,uuid,copy,hashlib,secrets
from contextlib import closing
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'app'))
from server7 import database,change,create_app,PROFILES
from flow5 import Stop
from evidence91 import record
from trace92 import verify
from claims92 import review
from pin92 import inspect,nm
def deny(op,fragment):
    try:op()
    except (Stop,ValueError) as e:
        assert fragment in str(e),(e,fragment);return
    raise AssertionError(fragment)
def compare():
    read=lambda n:json.loads((R/'docs'/n).read_bytes())
    rows=[x for x in read('tests91.json')['cases'].values() if 'draft' in x]+[dict(x,answer=x['gold']) for x in read('fresh91.json')['data'] if 'draft' in x]
    assert len(rows)==400
    for s in rows:assert sorted(review(s['rows'],s['draft']))==s['answer'],s['draft']
    for safe in ['请复核隔离记录。','建议重新紧固后轮接头。','尚未获准转序。','因果关系尚未确认。','拟更换零件。','未由工程师确认。','未完成整改，禁止放行。']:
        assert not review([['1','2','3']],['待核实。']*4+[safe]+['待核实。']*3),safe
    assert nm('0.1220')==3098800 and nm('0.1221')==3101340
    assert inspect([['0.122','0.128','0.1221']],2)[0]['risk']==False
    assert inspect([['0.122','0.128','0.1221']],3)[0]['risk']==True
    deny(lambda:nm('0.12209'),'四位')
def test():
    compare()
    rows,b=record()
    b['lineage']=dict(sheet=['RUN-1','IMG-3'],meter=['DEVICE-01'],drawingRef='DWG-1',capture='direct')
    for patch,reason in [({'meter':['RUN_1']},'共同'),({'capture':'copy'},'未知'),({'sheet':['Ｇ７－１']},'共同'),({'meter':['A','a']},'重复'),({'drawingRef':'device-01'},'图纸')]:
        deny(lambda:verify(rows,dict(b,lineage={**b['lineage'],**patch})),reason)
    deny(lambda:verify(rows,dict(b,root=' g7_1 ')),'规范化')
    ok=dict(action='创建',rows=[rows[0]+['mm']],station='首检',issue='测试',due='2027-01-20',proof91=b)
    with tempfile.TemporaryDirectory() as tmp:
        with closing(database(Path(tmp)/'t.db')) as db:
            def do(p,role=0,id=None):
                with db:return change(db,id,role,p)
            first=do(ok)
            other=copy.deepcopy(ok)
            other['proof91']['records'][0].update(root='ALIAS',at='2026-12-12T03:30:00+00:00',gauge='g-7',measured='20.0040')
            deny(lambda:do(other),'占用')
            num=first['id']
            do(dict(action='签收',rev=1,comment='核对'),1,num)
            def submit(**overrides):
                d=dict(action='送审',rev=2,comment='复测',record='R02',gauge='G8',method='换量具',checks=[dict(value='20.020',u='2')],independent=True)
                return do({**d,**overrides},1,num)
            deny(lambda:submit(gauge='g-7'),'换量具')
            deny(lambda:submit(record='IMG3'),'重复')
            deny(lambda:submit(independent=False),'确认')
            submit()
            a=dict(action='归档',rev=3,comment='查验')
            deny(lambda:do(a,2,num),'主管')
            end=do(dict(a,confirmedOrigin=True),2,num)
            assert end['state']=='已归档' and end['confirmedOrigin'] and len(end['trail'])==4
        keys=[secrets.token_urlsafe(24) for _ in PROFILES]
        app=create_app(tmp,keys);client=app.test_client()
        base='http://127.0.0.1:5197'
        def post(role,data):
            h={'Origin':base}
            h['X-Session']=client.post('/v7/login',base_url=base,headers=h,json=dict(user=PROFILES[role],password=keys[role])).get_json()['sid']
            return client.post('/v7/inches',base_url=base,headers=h,json=data)
        payload=dict(csv=(R/'docs/pins92.csv').read_text('utf8'))
        assert len(post(0,payload).get_json()['items'])==180
        assert post(1,payload).status_code==403
        assert post(0,dict(csv='point,min_in,max_in,act_in\nP1,1,2,1.00001')).status_code==409
    print('PASS exact inch units, permission checks, overlapping origins, reuse, independent retest, signoff, 400 historical reports')
if __name__=='__main__':test()
