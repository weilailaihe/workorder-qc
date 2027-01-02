"""Replay simulated gauge alerts against an independent Decimal script and the actual browser engine."""
from compare23 import receipt
from gauges23 import generate,build,result,audit
from protocol import compact,get
from baseline import relation
from contextlib import contextmanager
from pathlib import Path
import sys, json,collections,subprocess,tempfile,shutil,time,statistics
H=Path(__file__).resolve().parent
@contextmanager
def engine():
 with tempfile.TemporaryDirectory()as tmp:
    for f in ['scale.js','field/engine.js','field/scope.js','field/chain.js']:shutil.copyfile(H/f,Path(tmp)/Path(f).name)
    script="""const C=require('./chain');require('node:readline').createInterface({input:process.stdin}).on('line',s=>{
    const data=JSON.parse(s),r=C.analyze(data);console.log(JSON.stringify(r.items.map(x=>[x.lot,x.part]).sort((a,b)=>a[0].localeCompare(b[0])||a[1].localeCompare(b[1]))))})"""
    js=subprocess.Popen(['node','-e',script],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def analyze(body):
        js.stdin.write((compact(body)+'\n').encode());js.stdin.flush()
        return json.loads(js.stdout.readline())
    try:yield analyze
    finally:
        js.stdin.close();assert js.wait()==0
def score(truth,ans):
 actual=set(map(tuple,truth));found=set(map(tuple,ans or []))
 return dict(valid=int(ans!=None),correct=int(ans==truth),missing=len(actual-found),extra=len(found-actual),duplicates=len(ans or [])-len(found),missTicket=int(bool(actual-found)),truth=len(actual))
def compare(calls,n):
    records={};scores=collections.defaultdict(collections.Counter)
    for x in calls:
        if not x['id'].startswith('gauge-')or x['code']not in ('ok','limit'):continue
        _,j,count,arm,_=x['id'].split('-')
        if int(count)==n:records[int(j),arm]=x
    data=[]
    with engine()as analyze:
        for j in sorted(j for j,arm in records if arm=='aslogged'and (j,'bytool')in records):
            sample={'j':j}
            for arm in ['aslogged','bytool']:
                p,windows,rows,truth=generate(j,n,arm)
                if arm=='aslogged':
                    sample['alerts']=windows;sample['truth']=truth
                    d=build(j,windows,rows);base=sorted([json.loads(k)for k in relation(d)['ids']])
                    scores['script'].update(score(truth,base));assert base==truth
                assert truth==sample['truth']
                app=analyze(build(j,windows,rows))
                if arm=='aslogged':scores['app'].update(score(truth,app))
                assert app==truth
                r=records[j,arm];receipt(r,p,True)
                output=result(r['body']);m=score(truth,output)
                scores[arm].update(m);sample[arm]=dict(code=r['code'],output=output,tail=r['tail'],result=m)
            data.append(sample)
    value=dict(rows=n,total=len(data),score=scores,examples=data,spot=spot(records,n))
    if n==3400 and any(r['id'].startswith('gauge-') and '-0800-' in r['id']for r in calls):
        extra=compare(calls,800)
        value['short']=dict(n=800,total=extra['spot']['total'],score=extra['spot']['score'],bytag=extra['spot']['bytag'])
    return value
def interpret(row):
    import re
    raw=(row.get('body')or '').strip().strip(chr(96)).removeprefix("json").strip().strip('"')
    raw=re.sub(r'[ ,\[\]\s]','',raw)
    return raw if re.fullmatch('[01]{8}',raw)else '????????'
def spot(records,n):
    scores=collections.defaultdict(collections.Counter)
    tagscores=collections.defaultdict(collections.Counter)
    cases=[]
    with engine()as analyze:
        complete=sorted(j for j,a in records if a=='log8'and(j,'sort8')in records)
        subset={j for j in complete if (j,'rows8')in records}
        for j in complete:
            item={'j':j}
            for k in ['log8','sort8']+(['rows8']if j in subset else []):
                p,w,rows,y,q,tags,focus=audit(j,n,k)
                if k=='log8':
                    item.update(alerts=w,y=''.join(y),asks=q,tags=tags,points=focus)
                    d=build(j,w,rows)
                    batch=set(map(tuple,analyze(d)))
                    script={tuple(json.loads(a))for a in relation(d)['ids']}
                    assert script==batch
                    assert ['1' if tuple(pair) in batch else '0'for pair in q]==y
                    assert {tuple(row[:2])for row in focus}==set(map(tuple,q))
                else:assert q==item['asks']and focus==item['points']and ''.join(y)==item['y']
                r=records[j,k];receipt(r,p,True)
                pred=interpret(r)
                item[k]=[r['tail'],pred]
                for key in [k]+(['subset-'+k]if j in subset else []):
                    scores[key].update(calls=1,cost=r['fee'],exact=int(pred==item['y']),valid=int('?'not in pred))
                    for label,x,t in zip(y,pred,tags,strict=True):
                        row=dict(total=1,correct=int(x==label),risk=int(label=='1'),miss=int(label=='1'and x=='0'),extra=int(label=='0'and x=='1'),unknown=int(x=='?'))
                        scores[key].update(row);tagscores[key+'-'+t].update(row)
            if j in subset and (j,'reason8') in records:
                r=records[j,'reason8'];receipt(r,p,True)
                assert records[j,'reason8']['id'].split('-')[-1]==records[j,'rows8']['id'].split('-')[-1]
                item['reason8']=[r['tail'],interpret(r)]
                for k in ['log8','sort8','rows8','reason8']:
                    rr=records[j,k];row=scores['four-'+k];pred=item[k][1]
                    row.update(calls=1,cost=rr['fee'],exact=int(pred==item['y']),valid=int('?'not in pred),limit=int(rr['code']=='limit'),seconds=rr['wall'])
                    for z,x in zip(y,pred,strict=True):
                        row.update(total=1,correct=int(x==z),risk=int(z=='1'),miss=int(z=='1' and x=='0'),extra=int(z=='0' and x=='1'),unknown=int(x=='?'))
            cases.append(item)
    for k,z in scores.items():z['cost']=round(z['cost'],7)
    return dict(total=len(complete),score=scores,bytag=tagscores,examples=cases)
if __name__=='__main__':
    if 'test'in sys.argv:
        with engine()as a:
            for j in range(8):
                _,w,rows,truth=generate(j,3400,'aslogged');d=build(j,w,rows)
                assert sorted(json.loads(i)for i in relation(d)['ids'])==truth==a(d)
        print('Eight alert fixtures match independent reference')
    else:
        s=compare(get(H/'evidence/wide-calls.json'),3400)
        print(s['total'],dict(s['score']))
        assert s==get(H/'evidence/gauge-test.json')