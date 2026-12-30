"""Deterministic evidence fault injection. Separate the reference from the shared transcription."""
from pathlib import Path
import json,sys,csv,io,random,hashlib,collections,sqlite3,tempfile,uuid,base64,os,secrets
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'app'))
from proof91 import verify,parse_file,risk,FIELDS
from work7 import convert,normalize
from flow5 import Stop
from reading import judge,parse,RATES
from server7 import database,change
def mm(v):return f'{v//1000}.{v%1000:03}'
def record(i=1):
    raw=20004+i-1
    r=dict(part='B20',serial=f'S{9000+i}',batch='B16',drawing='V3',effective='2026-09-01',point='M01',nominal=mm(raw+21),minus='0.020',plus='0.020',critical='1',gauge='G7',measured=mm(raw),at='2026-12-12T11:30:00+08:00',root='G7-'+str(i))
    bundle=dict(part=r['part'],serial=r['serial'],batch=r['batch'],drawing=r['drawing'],root='FORM-'+str(i),checked=True,records=[r])
    return [[mm(raw+1),mm(raw+41),mm(raw)]],bundle
def faults():
    groups=['共同错读实测','共同错读公差','小数点错位','单位混淆','旧版图纸','工件错配','复用凭证','无冲突对照']
    ids=[k for k,n in enumerate([100,100,50,50,50,50,50,100]) for _ in range(n)]
    random.Random(731028).shuffle(ids)
    results=[]
    with tempfile.TemporaryDirectory() as temp:
        db=database(Path(temp)/'lab.sqlite')
        try:
            for i,k in enumerate(ids,1):
                rows,bundle=record(i);a=rows[0];z=convert(a[2],'mm')
                if k==0:a[2]=mm(z+2+i%37)
                if k==1:a[0]=mm(z-2-i%11)
                if k==2:a[2]=mm(z*10)
                if k==3:a[2]=mm(z*100)
                if k==4:bundle['records'][0]['drawing']='V2'
                if k==5:bundle['records'][0]['serial']='S1010'
                if k==7 and i%2:a[2]=bundle['records'][0]['measured']=mm(z+10)
                data=dict(action='创建',rows=[a+['mm']],station='轴套',issue='试验',due='2027-01-20',proof91=bundle)
                if k==6:
                    # Each historical repeat test starts with its own empty ledger.
                    db.close()
                    db=database(':memory:')
                    with db:change(db,None,0,data)
                try:
                    if k==6:
                        with db:change(db,None,0,data)
                    else:verify(rows,bundle)
                    blocked=False;reason='依据一致，保留人工核验'
                except Stop as e:blocked=True;reason=str(e)
                results.append(dict(id=i,group=groups[k],modelA=a,modelB=a,reference=bundle,blocked=blocked,reason=reason,expected=k!=7))
        finally:db.close()
    return results
def routes():
    src=json.loads((R/'docs/readings.json').read_bytes())
    out={}
    for group in ('cases','stress'):
        data=src[group]
        for mode in (['Q','D','T','DQ','auto'] if group=='cases' else ['Q','D','DQ','auto']):
            counts=collections.Counter();cost=0
            for p in data:
                primary=parse(p['Q']['out'])
                def to_cell(x):
                    if not x or '!' in x or '?' in x:return None
                    n,t,y=(convert(t,'mm') for t in x[:3])
                    return [n-t,n+t,y]
                escalate=group=='stress' or risk([to_cell(primary.get(v[0])) for v in p['truth']],2)
                keys=('DQ' if escalate else 'Q') if mode=='auto' else mode
                if len(keys)==2:counts['dual']+=1
                for m in keys:cost+=sum(a*b for a,b in zip(p[m]['usage'],RATES[m]))/1e6
                a,b=[parse(p[x]['out']) for x in [keys[0],keys[-1]]]
                for v in p['truth']:
                    j,*_,gold=v
                    label=a[j][-1] if keys=='T' else judge(a.get(j),b.get(j))
                    counts['hit']+=gold==label=='外';counts['fp']+=gold!='外' and label=='外'
                    counts['miss']+=gold=='外' and label in ('内','边')
                    counts['held']+=label=='核'
                    counts['right']+=label==gold
            out[group+'-'+mode]=dict(counts,fee=round(cost,8),per=round(cost/len(data),8))
    return out
def simulate():
    from workflow81 import Simulator,create_app,PROFILES,make,ORDERS
    font=next(p for p in ['C:/Windows/Fonts/arial.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'] if Path(p).exists())
    sim=Simulator();sim.fault=None;sim.points=[1,2,3,4]
    with tempfile.TemporaryDirectory() as tmp:
        keys=[secrets.token_urlsafe(25) for _ in PROFILES]
        client=create_app(tmp,keys,sim).test_client()
        host='http://127.0.0.1:5197';headers={'Origin':host}
        headers['X-Session']=client.post('/v7/login',base_url=host,headers=headers,json=dict(user=PROFILES[0],password=keys[0])).get_json()['sid']
        for case,x,dual in [('ordinary',20025,False),('unclear',20025,True),('close',20006,True),('outside',20004,True),('common',20014,True)]:
            sim.calls=collections.Counter();order=ORDERS[0];serial='S9001'
            raw=[dict(N=20025+j,L=20005+j,H=20045+j,X=x+j) for j in range(4)]
            p=dict(mode='sheet',station='轴套',note='离线样本',order=order,auto91=True,low91=case=='unclear',critical91=case=='common',serial=serial,consent=True)
            if case=='common':
                _,p['proof91']=record(1)
                items=p['proof91']['records']
                items.extend(dict(items[0],point=f'M0{j+1}',nominal=mm(20025+j),measured=mm(20004+j)) for j in range(1,4))
            sim.answer={serial:['mm']+[' '.join(mm(row[k]) for k in order) for row in raw]}
            p['image']='data:image/png;base64,'+base64.b64encode(make(p,dict(raw=raw,unit='mm'),font)).decode()
            resp=client.post('/v7/live',base_url=host,headers=headers,json=p,buffered=False)
            events=[json.loads(s) for s in resp.response]
            assert sim.calls['imageQ']==1 and sim.calls['imageD']==int(dual),(case,sim.calls,events[-1])
            assert events[-1]['step']=='stop' and all(not e.get('ticket') for e in events)
            if case=='common':assert '10 μm' in events[-1]['error']
            print(case,events[-1]['error'])
def main():
    out=faults()
    print('faults',len(out),sum(r['blocked'] for r in out),'unexpected',sum(r['expected']!=r['blocked'] for r in out))
    a=routes();print(a)
    result=dict(faults=out,routes=a)
    path=R/'docs/evidence91.json'
    if '--write' in sys.argv:path.write_text(json.dumps(result,ensure_ascii=False,indent=1),'utf8')
    else:assert json.loads(path.read_bytes())==result
    simulate()
    assert all(r['expected']==r['blocked'] for r in out)
if __name__=='__main__':main()
