"""Offline acceptance tests. Run from repository root; no API key or outbound calls."""
import sys,secrets,os,sqlite3,io,json,random,subprocess,tempfile,math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
from server7 import create_app,PROFILES
from hold7 import orders
from work7 import normalize,inspect_rows
from openpyxl import load_workbook
from meter7 import Meter
from flow5 import Stop
from unittest.mock import patch

def check():
    rng=random.Random(4897)
    for i in range(2000):
        lo=rng.randrange(1200,870000);hi=lo+rng.randrange(2,300)
        v=[lo-1,lo,lo+1,hi-1,hi,hi+1][i%6]
        r=inspect_rows(normalize([[str(lo),str(hi),str(v),'um']]))[0]
        assert r['code']=='LBNNBH'[i%6] and r['delta']==int(i%6 in (0,5))
    for i in range(200):
        base=[str(10000+i),str(10060+i),str(9999+i)]
        assert len({str(normalize([[str(int(v)/k) for v in base]+[u]])) for k,u in [(1,'μm'),(1000,'mm'),(10000,'cm')]})==1
    for i in range(300):
        row=['1','2',str(i+1),'mm']
        try:
            normalize([[row],[row,row],[['1','2','NaN','mm']],[['2','1','1','cm']],[['1','2','1','in']],[[str(i+1),'2','3']],[['1','2','1.0005','mm']],[]][1+i%7])
            raise AssertionError(i)
        except ValueError:pass
        mixed=normalize([['20','20.05','20.051','mm'],['1','2','0.999','mm'],[str(100+i),str(101+i),str(101+i),'um']])
        assert [t['code'] for t in inspect_rows(mixed)]==['H','L','B']
    keys=[secrets.token_hex(15) for i in PROFILES]
    url='http://127.0.0.1:5197'
    def open_server():
        nonlocal clients,headers
        app=create_app(d,keys);app.config.update(TESTING=True)
        clients=[app.test_client() for i in keys]
        headers=[]
        for i,c in enumerate(clients):
            r=c.post('/v7/login',base_url=url,headers={'Origin':url},json={'user':PROFILES[i],'password':keys[i]})
            headers.append({'Origin':url,'X-Session':r.get_json()['sid']})
    def do(i,code=200,**data):
        r=clients[i].post('/v7/change',base_url=url,headers=headers[i],json=data)
        assert r.status_code==code,(r.status_code,r.get_json())
        return r.get_json()
    clients=[];headers=[]
    os.environ['QC_CAP']='0'
    with tempfile.TemporaryDirectory() as d:
        open_server()
        assert clients[0].get('/v7/orders',base_url=url).status_code==401
        assert clients[0].post('/v7/change',base_url=url,json={}).status_code==403
        targets=[]
        for i,(item,truth) in enumerate(orders(100,74633)):
            body=dict(action='创建',rows=[r+['mm'] for r in item['rows']],station=item['station'],issue=item['note'],due='2027-01-05')
            do(1,403,**body);r=do(0,**body);k=r['id']
            job=dict(id=k,rev=1,action='签收',comment='核查量具编号')
            do(2,403,**job);do(1,**job);do(1,409,**job)
            bad=dict(action='送审',id=k,rev=2,comment='交叉复核',method='同件复核',gauge='G2',record='R1')
            do(1,400,**bad)
            r=do(1,**bad,checks=[dict(value=x[2],u='1') for x in item['rows']])
            assert not all(x['ok'] for x in r['checks'])
            deny=dict(action='归档',id=k,rev=3,comment='复核')
            do(1,403,**deny);do(2,409,**deny)
            targets.append((k,bad,item['rows']))
        open_server()
        for k,bad,rows in targets:
            do(2,id=k,action='退回',rev=3,comment='仍然触限')
            checks=[dict(value=f'{(float(l)+float(h))/2:.3f}',u='2') for l,h,v in rows]
            bad.update(rev=4,checks=checks)
            do(1,400,**bad);bad.update(record='R2');do(1,**bad)
            r=do(2,id=k,rev=5,action='归档',comment='确认未触限，人工复核')
            assert r['state']=='已归档' and r['rev']==6 and len(r['rounds'])==2
        resp=clients[2].get('/v7/ledger.xlsx',headers=headers[2],base_url=url)
        wb=load_workbook(io.BytesIO(resp.data))
        assert wb.worksheets[0].max_row==101 and wb.worksheets[2].max_row==601
        assert clients[2].get('/v7/version?id='+targets[0][0]+'&rev=3',headers=headers[2],base_url=url).get_json()['state']=='待复核'
        db=Path(d)/'workflow.sqlite';bak=Path(d)/'saved.sqlite'
        for cmd,env,file in [('backup',d,bak),('restore',str(Path(d)/'restore'),bak)]:
            subprocess.run([sys.executable,str(root/'app/server7.py'),cmd,str(file)],check=True,env={**os.environ,'QC_HOME':env})
        c=sqlite3.connect(Path(d)/'restore'/'workflow.sqlite')
        assert c.execute('select count(*) from history').fetchone()[0]==600
        assert all(json.loads(x)['state']=='已归档' for x, in c.execute('select data from orders'));c.close()
        m=Meter(Path(d)/'ledger.sqlite',.1,dict(a=.09))
        def reserve(i):
            try:m.reserve(str(i),'t','a',.021,{});return True
            except Stop:return False
        with ThreadPoolExecutor(6) as pool:assert sum(pool.map(reserve,range(24)))==4
        from requests import ReadTimeout
        class Fake:
            status_code=429
        with patch.dict(os.environ,{'OPC_KEY':'fixture','OPC_URL':'https://opencsg.com/aigateway/v1/chat/completions','QC_ALLOW_AI':'1'}),patch('meter7.requests.post') as post,patch.object(m,'schedule'):
            post.side_effect=[Fake(),Fake(),Fake(),ReadTimeout()]
            for error in (Stop,ReadTimeout):
                try:m.call('offline','a','Q','demo',32)
                except error:pass
                else:raise AssertionError('interruption')
            assert post.call_count==4
    print('PASS: 2000 boundaries, 200 conversions, 300 invalid, 300 mixed, 100 closed, 600 revisions, 300 wrong-role denials, 100 risky closures denied, backup/restore, Excel, budget concurrency, timeout, rate limit')
if __name__=='__main__':check()
