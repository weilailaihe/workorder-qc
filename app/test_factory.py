"""No online requests or real orders in this test."""
import os,json,tempfile
from pathlib import Path
from unittest.mock import patch
import requests
from gateways import MAIN,YAN,access
os.environ.update(OPC_URL=YAN,OPC_KEY='dummy-main')
os.environ.pop('YANCHENG_API_KEY',None)
from app import app,infer
from field_check import selection
from factory_ui import records
assert not access()
os.environ['YANCHENG_API_KEY']='dummy-main'
assert not access()
os.environ['YANCHENG_API_KEY']='dummy-yan'
assert access()=='dummy-yan'
with patch.dict(os.environ,OPC_URL='https://example.org'):assert not access()
def fake(lines,code=200):
    r=requests.Response();r.status_code=code;r.headers['Content-Type']='text/event-stream'
    r._content='\n\n'.join('data: '+(l if isinstance(l,str) else json.dumps(l)) for l in lines).encode()
    return r
seq=[dict(id='sampleabcdef',choices=[dict(delta=dict(content='{"kind":"毛刺",'))]),dict(choices=[dict(delta=dict(content='"evidence":"边缘突起"}'),finish_reason='stop')]),dict(choices=[],usage=dict(total_tokens=57)),'[DONE]']
with patch('app.requests.post',return_value=fake(seq)) as api:
    log={};assert infer('模拟','',log)[:2]==('毛刺','边缘突起')
    assert log['request_id']=='abcdef' and log['usage']['total_tokens']==57 and log['endpoint']==YAN
    assert api.call_args.args[0]==YAN and api.call_args.kwargs['json']['stream'] and not api.call_args.kwargs['allow_redirects']
    assert api.call_args.kwargs['headers']['Authorization']=='Bearer dummy-yan'
    assert 'dummy' not in json.dumps(log)
for lines,code in [(seq[:-1],200),(seq[:1]+['[DONE]'],200),([{'error':'bad'}],200),(seq,401),(seq,302)]:
    with patch('app.requests.post',return_value=fake(lines,code)) as api:
        try:infer('模拟','')
        except (ValueError,requests.HTTPError):pass
        else:raise AssertionError()
        assert api.call_count==1
print('PASS salt city isolated stream / failure / foreign gateway')
d=records();rows=d['rows'];audit=list(map(json.loads,Path('field-main.jsonl').read_text(encoding='utf8').splitlines()))
assert [x['name'] for x in selection()]==[x['name'] for x in audit]
assert len(audit)==24 and all(x['ok'] and x['gateway']=='opencsg.com' and x['finish']=='stop' for x in audit)
assert sum(x['usage']['total_tokens'] for x in audit)==8483
for fn,pair in [(lambda x:x['pred'],(8,1)),(lambda x:x['score']>=d['threshold'],(10,1)),(lambda x:x['old'],(6,0)),(lambda x:x['pred'] or x['score']>=d['threshold'],(11,1))]:
    assert tuple(sum(int(fn(r)) for r in audit if r['y']==y) for y in [1,0])==pair
assert len(rows)==565 and len(set(x['name'] for x in rows))==565
assert [sum(x['y']==y and (x['score']>=d['threshold'])==p for x in rows) for y,p in [(1,1),(0,1),(1,0),(0,0)]]==[82,2,16,465]
print('PASS 565 photos, 24 gateway responses, outcomes')
with tempfile.TemporaryDirectory() as td:
    app.config.update(TESTING=True,DB=str(Path(td,'temp.db')))
    c=app.test_client();base='http://127.0.0.1:5189'
    def send(p,**kwargs):return c.post(base+p,data=kwargs,headers={'X-QC':'1'})
    assert c.get(base+'/factory').status_code==200
    assert c.post(base+'/factory/order/159').status_code==403
    assert send('/factory/order/565').status_code==404
    for i in [159,165,346]:
        r=send('/factory/order/'+str(i));assert r.status_code==200,r.status_code
        item=r.get_json();assert item['demo'] and item['kind']=='待复核' and item['img'].startswith('data:image')
        p='/api/'+str(item['id'])
        task=dict(owner='test',due='2027-01-01',done='on',proof='模拟复检')
        assert send(p,**task).status_code==400
        if rows[i]['y']:
            assert send(p+'/review',kind='划伤',who='模拟',why='核对原始标注存在划伤').status_code==200
            assert send(p,**task).get_json()['done']
print('PASS recalculate, review, block, close')

