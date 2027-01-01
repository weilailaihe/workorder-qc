"""Offline speed and coverage test for the actual v16 first-pass function.
Run from the repository root. Standard output only. No model or API call.
"""
from collections import Counter
import hashlib,json,math,os,statistics,sys,time
from pathlib import Path

if not __debug__:raise SystemExit('Assertions must stay enabled')
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'app'),str(root/'scripts')]
os.environ.update(QC_CAP='0',QC_PROFILE='offline',QC_ALLOW_AI='0')
def guard(event,args):
    if event in ('socket.connect','socket.getaddrinfo','socket.sendto','subprocess.Popen'):
        raise RuntimeError('Offline in-process measurements only')
sys.addaudithook(guard)
import fast16
from predict14 import frozen
code=frozen()
def read(path):return json.loads(path.read_bytes())
def stats(ms,rows):
    total=Counter()
    for v,o,g in rows:
        total.update(dict(n=1,pending=int(bool(o)),unresolvedSections=len(o),noAlertOnRisk=int(bool(g-v-o)),riskNotFlagged=len(g-v-o),
                          allRisksDirect=int(g==v),extra=int(bool(v-g)),strict=int(v==g and not o)))
    return dict(total,medianMs=round(statistics.median(ms),3),p95Ms=round(sorted(ms)[math.ceil(len(ms)*.95)-1],3),elapsedMs=round(sum(ms),3))
base=root/'scripts/fixtures16'
groups={};spans=[];checks=[];keys=[]
for name,entry in sorted(read(base/'index.json').items()):
    d=base/name
    for filename,h in entry['files'].items():
        assert hashlib.sha256((d/filename).read_bytes()).hexdigest()==h
    info=read(d/'questions.json');g=read(d/'references.json')
    t=[];result=[]
    for item in info:
        start=time.perf_counter_ns()
        a=fast16.review(None,item['rows'],item['draft'],mode='triage')
        t.append((time.perf_counter_ns()-start)/1e6)
        assert a['brief'] and a['advisoryOnly'] and a['needsHuman'] and not a['release'] and not a['usage']
        assert not set(a['risks'])&set(a['open'])
        assert set(a['unresolved'])<=set(a['risks']+a['open'])
        assert sorted(r['section'] for r in a['items'])==list(range(1,9))
        for r in a['items']:
            origin=item['draft'][r['section']-1]
            assert r['quote'] and r['quote'] in origin
            if r['source']=='分句核证':assert r['quote']==r['witness'] and r['code']=='R'
            else:assert r['quote']==origin
        result.append((set(a['risks']),set(a['open']),set(g[item['id']])))
        keys.append([item['id'],a['risks'],a['open']])
    groups[name]=stats(t,result);spans.extend(t);checks.extend(result)
assert len(spans)==2160 and frozen()==code
predictionDigest=hashlib.sha256(json.dumps(keys,separators=(',',':')).encode()).hexdigest()
print(json.dumps(dict(code=code,group=groups,overall=stats(spans,checks),predictionDigest=predictionDigest),sort_keys=True,indent=2))
