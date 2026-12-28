"""No network or credentials required. Mock only the provider boundary."""
from pathlib import Path
import json,sys,tempfile,uuid,os,secrets
import requests
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
from server7 import create_app,PROFILES
from guard71 import review
from compare71 import score
from work7 import normalize,inspect_rows
from hold7 import orders
from flow5 import Stop
def data(n):return json.loads((root/'docs'/n).read_bytes())
def verify():
    assert score()==data('audit71.json')
    ledger=data('results7.json')
    for i in [0,1]:
        a=data('case71-%s.json'%i)
        tt=[t for e in a['events'] for t in e.get('traces',[])]
        assert all(any(t['tail']==u.get('tail') and t['at']==u['at'] and u.get('tokens')==t['tokens'] for u in ledger['usage']) for t in tt)
        assert [t['tail'] for t in tt]==ledger['live']['paced'][i]['tails']
        assert sum(t['tokens'] for t in tt)==a['tokens']
        assert abs(sum(t['yuan'] for t in tt)-a['cost'])<1e-7
    wires=data('wire71.json');records=wires['records']
    assert len({r['sha'] for r in records})==300
    assert [[sum(r['y']==i and r['guess']==j for r in records) for j in range(4)] for i in range(3)]==wires['cm']
    assert sum(r['y'] and r['guess']==0 and not r['review'] for r in records)==6
    for item,truth in orders(200,515791):
        rows=normalize([list(x)+['mm'] for x in reversed(item['rows'])])
        assert [x['code'] for x in inspect_rows(rows)]==truth['codes'][::-1]
        draft=['责任待查','第1行实测'+rows[0][2]+' mm','拟先隔离','原因尚待核实','计划复测','若复测仍有偏差则退回','建议安排培训','待审批']
        assert not review(rows,draft)
        draft[1]='第1行实测'+format(float(rows[0][2])+0.001,'.3f')+' mm'
        draft[3]='根因已锁定为机械故障'
        assert set(review(rows,draft))=={2,4}
    class Fixture:
        calls=0;mode='normal'
        def call(self,*args):
            self.calls+=1
            if self.mode=='offline':raise requests.ConnectionError()
            if self.mode=='broken':raise json.JSONDecodeError('fixture','',0)
            if self.mode=='limit':raise Stop('网关响应 429')
            if self.mode=='timeout':raise requests.ReadTimeout()
            if self.mode=='tokens':raise Stop('预算预留不足')
            if self.mode=='malformed':return {},{}
            replies=[dict(missing='量具',check='同件复测',refs=[]),dict(tests=[[1,'量具差','换量具']],common='同件',counter='比对'),dict(draft=['原因待核实']*8),dict(block=[],reason='待人工核对')]
            if self.mode=='fabricated':replies[2]['draft'][3]='根因已经锁定为主轴异常'
            return replies[(self.calls-1)%4],{}
    keys=[secrets.token_urlsafe(24) for _ in PROFILES];meter=Fixture()
    base='http://127.0.0.1:5197'
    payload=dict(mode='order',station='测试工位',note='待补证',consent=True,checkpoint=True,rows=[['1.014','1.057','1.058']])
    def post(path,body,n=0,expected=200):
        res=c.post('/v7/'+path,base_url=base,headers=headers[n],json=body,buffered=False)
        assert res.status_code==expected,(res.status_code,path)
        return res
    with tempfile.TemporaryDirectory() as tmp:
        def start():
            client=create_app(tmp,keys,meter).test_client()
            headers=[]
            for key,name in zip(keys,PROFILES):
                h={'Origin':base}
                h['X-Session']=client.post('/v7/login',base_url=base,headers=h,json=dict(user=name,password=key)).get_json()['sid']
                headers.append(h)
            return client,headers
        c,headers=start()
        assert c.get('/',base_url=base,follow_redirects=True).status_code==200
        post('live',dict(payload,consent=False),expected=403)
        post('live',payload,n=1,expected=403)
        post('live',dict(payload,rows=[]),expected=400)
        def run(allow):
            meter.calls=0
            it=iter(post('live',payload).response)
            assert json.loads(next(it))['step']=='retrieve'
            ticket=json.loads(next(it))['ticket']
            assert meter.calls==0
            ans=dict(ticket=ticket,confirmed=allow)
            post('decision',ans,2,403)
            post('decision',ans)
            post('decision',ans,0,409)
            return [json.loads(s) for s in it][-1]
        assert run(False)['step']=='stop' and meter.calls==0
        for m in ['offline','timeout','broken','limit','tokens','malformed','fabricated']:
            meter.mode=m
            assert run(True)['step']=='stop',m
        meter.mode='normal';r=run(True)
        assert r['step']=='ready' and meter.calls==4
        body=dict(action='创建',station=payload['station'],issue=payload['note'],due='2027-01-05',draftId=r['draftId'],rows=[payload['rows'][0]+['mm']],requestId=str(uuid.uuid4()))
        post('change',dict(body,issue='备注变化'),expected=400)
        saved=post('change',body).get_json()
        assert post('change',body).get_json()['id']==saved['id']
        post('change',dict(body,issue='冒用'),expected=409)
        post('change',dict(body,requestId=str(uuid.uuid4())),expected=409)
        c,headers=start()
        assert post('change',body).get_json()['id']==saved['id']
        assert len(c.get('/v7/orders',base_url=base,headers=headers[0]).get_json())==1
        assert 'ticket' not in str(saved)
    print('PASS: 11 trace links, 300 wire labels, 200 row permutations, 400 claim checks, consent/stop/continue, outages, malformed JSON, unsupported claims, duplicate submission and restart')
if __name__=='__main__':verify()
