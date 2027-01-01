"""Recompute all published paired text-table metrics, offline. Standard library only."""
import sys,math,json,statistics,hashlib
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
import paired16
from measurement16 import read_point,decide
from transcript16 import parse
from decimal import Decimal

def metrics(docs,mode):
    success=[d for d in docs if d[mode]['status']=='ok']
    ms=sorted(d[mode]['seconds']for d in success)
    counts=Counter()
    for d in success:
        decisions=[];arithmetic=[]
        for observed,reference in zip(d[mode]['rows'],d['reference']):
            assert observed[0]==reference[0]
            x=read_point(observed)
            # Independent check of the reference using Decimal in the original unit.
            _,_,v,lo,hi,actual,expected=reference
            lower=Decimal(v)+Decimal(lo);upper=Decimal(v)+Decimal(hi)
            if actual=='?':truth='缺'
            else:
                a=Decimal(actual)
                truth='边' if a in (lower,upper) else '内' if lower<a<upper else '外'
            assert expected==truth
            counts['points']+=1
            counts['correctRead']+=x==read_point(reference)
            counts['requiresRetest']+=truth in ('边','外')
            counts['missing']+=truth=='缺'
            for key,label,dst in [('model',observed[-1],decisions),('recheck',decide(x),arithmetic)]:
                dst.append(label==truth)
                counts[key+'Correct']+=label==truth
                counts[key+'FalseInside']+=truth in ('边','外') and label=='内'
                counts[key+'FalseHold']+=truth=='内' and label in ('边','外')
                counts[key+'Filled']+=truth=='缺' and label!='缺'
        counts['modelPerfectSheets']+=all(decisions)
        counts['recheckPerfectSheets']+=all(arithmetic)
    total=sum(d[mode].get('estimatedYuan',0) for d in success)
    return dict(assigned=len(docs),valid=len(success),states=dict(Counter(d[mode]['status'] for d in docs)),**counts,
        medianSeconds=round(statistics.median(ms),4),p95Seconds=ms[math.ceil(.95*len(ms))-1],
        meanEstimatedYuan=round(total/len(success),9),estimatedYuan=round(total,8))
def readback():
    f=ROOT/'docs/evidence16/measurements.json'
    doc=json.loads(f.read_bytes())
    assert doc['plan']==paired16.plan() and doc['type']=='synthetic-text'
    items=doc['items']
    assert [v['index'] for v in items]==list(range(256))
    modes=['direct','deliberate']
    for i,r in enumerate(items):
        inp,truth=paired16.cases(i)
        assert r['source']==inp and r['reference']==truth
        for m in modes:
            v=r[m]
            if v['status']!='ok':continue
            assert v['rowSetSHA256']==hashlib.sha256(json.dumps(v['rows'],separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
            assert len(parse(inp,dict(rows=v['rows'])))==8
    both=[r for r in items if all(r[m]['status']=='ok'for m in modes)]
    report={k:{m:metrics(z,m)for m in modes}for k,z in [('all',items),('paired',both)]}
    for trial in json.loads((f.parent/'workstation.json').read_bytes()):
        receipt=trial['trace']
        assert receipt['http']==200 and receipt['model']==doc['model']
        assert sum(receipt['usage'])==receipt['tokens'] and not trial['release'] and trial['orderUnchanged']
    return report
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run without -O')
    print(json.dumps(readback(),indent=2,ensure_ascii=False))
