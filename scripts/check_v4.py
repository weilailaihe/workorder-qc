"""Independent offline scoring. No credentials or network required."""
from pathlib import Path
from collections import Counter
import re,json,sys,hashlib
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'app'))
from engineer4 import cases,catalog
def accept(row,a):
    if not isinstance(row,list) or len(row)!=5 or row[-1] not in ('um','mm'):return
    pattern=r'[0-9]{1,6}' if row[-1]=='um' else r'[0-9]{1,3}\.[0-9]{3}'
    if not all(isinstance(v,str) and re.fullmatch(pattern,v) for v in row[:4]):return
    p,b,c,d=[int(v.replace('.','')) for v in row[:4]]
    n,l,u,x=[(p,p-b,p+c,d),(b,b-c,b+d,p),(p,b,c,d),(d,p,b,c),(d,b,c,p),(c,d,p,b)][a]
    if 0<l<n<u and x>0:return (n,l,u,x)
def choose(r,mode):
    def read(k):return accept(r.get(k),r['layout'])
    if len(mode)==1:return read(mode)
    first,second=read('D'),read('Q')
    if first and first==second:return first
    if mode=='route':
        m=read('M')
        if m and m in (first,second):return m
def score(data,mode):
    v=dict.fromkeys('correct wrong held protected unsafe out detected missed escalated'.split(),0)
    for r in data:
        pred=choose(r,mode);gt=accept(r['raw'],r['layout'])
        invalid=r['kind'] in [2,6,7]
        if mode=='route' and not choose(r,'DQ'):v['escalated']+=1
        if invalid:v['protected']+=1
        v['held' if not pred else 'wrong' if invalid or pred!=gt else 'correct']+=1
        if invalid and pred:v['unsafe']+=1
        if not invalid and (gt[3]<gt[1] or gt[3]>gt[2]):
            v['out']+=1
            if pred:v['detected' if pred[3]<pred[1] or pred[3]>pred[2] else 'missed']+=1
    return v
def evaluate(data):
    result={}
    for name,group in [('dev',data[:800]),('hold',data[800:]),('all',data),('paired',[r for i,r in enumerate(data) if i//10%4==0])]:
        result[name]={m:score(group,m) for m in ['D','Q','M','DQ','route']+(['T'] if name=='paired' else [])}
    return result
def verify():
    x=json.loads((base/'docs/audit4.json').read_text('utf8'))
    rows=x['rows'];assert len(rows)==1000 and len(set(r['id'] for r in rows))==1000
    assert all((r['layout']==5)==(i>=800) for i,r in enumerate(rows))
    assert Counter(r['kind'] for r in rows)=={i:100 for i in range(10)}
    assert evaluate(rows)==x['scores']
    assert all(all(k in r for k in 'DQM') for r in rows)
    assert len(x['images'])==100
    for name,h in x['examples'].items():assert hashlib.sha256((base/'docs'/name).read_bytes()).hexdigest()==h
    assert sum(sum(r.get('usage',[])) for r in x['requests'])+sum(x['embeddingTokens'])==x['tokens']
    assert x['tokens']+sum(r['usage']['total_tokens'] for r in x['liveReview'])==x['totalIncludingLive']==525281
    assert len(x['requests'])==369 and sum('error' not in t for t in x['requests'])==358
    for i in range(100):
        for m in 'DQM':
            req=[r for r in x['requests'] if r['name']==f'tickets/{i}/{m}' and 'error' not in r]
            assert len(req)==1 and req[0]['finish']=='stop'
    print('1000 cards + 200-card subset; score, token & integrity checks OK',x['scores']['hold']['route'])
    y=json.loads((base/'docs/cases4.json').read_text('utf8'))
    for label,expected in [('plain',11),('context',12)]:
        assert sum(ids[0].startswith(f'E{i//2+1}-') for i,ids in enumerate(y[label][:12]))==expected
    for c,t in zip(cases(),y['cases'],strict=True):
        assert c['facts']==t['facts']
        a,b,d,review,attack=[u['out'] for u in t['rounds']]
        assert all(a.get(z) for z in ['gap','check','fact'])
        assert len(b['why'])==5 and set(b['fish'])==set('人机料法环测')
        assert len(d['draft'])==8 and {2,6,8}<=set(attack['block'])
        assert len(t['matches'])==3 and all(catalog()[k]==v for k,v in t['matches'].items())
    print('6 case files, 30 staged responses and 18 planted contradictions OK')
if __name__=='__main__':verify()
