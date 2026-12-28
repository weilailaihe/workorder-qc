"""Score published, de-identified responses directly. No model access."""
from pathlib import Path
import json,hashlib,sys,collections,statistics,re,math
root=Path(__file__).resolve().parents[1];docs=root/'docs'
sys.path.insert(0,str(root/'app'))
from form5 import pair
from orders6 import orders,oracle,fingerprint
def load(name):return json.loads((docs/name).read_bytes())
def digest(a):
    return hashlib.sha256(json.dumps(a,separators=(',',':')).encode()).hexdigest()
def glare(panels):
    assert digest([p['ref'] for p in panels])=='5279b32ad7f0eb91d50f26c010519bad2a0767a5dea765b4c36e9aa03aa0e5ee'
    sums=collections.Counter()
    cases=[]
    for p in panels:
        for a in p['ref']['items']:
            i=a['affected'];sid=a['id'];key=sid,a['order'],i
            raw,gain=[pair(p[k+'D']['out'],p[k+'Q']['out'],*key) for k in ['raw','gain']]
            should=a['severity']==5
            def label(v):return 'hold' if not v else 'bad' if should or v!=a['rows'][i] else 'ok'
            if should:
                sums['masked']+=1
                sums['rawMasked']+=int(bool(raw));sums['gainMasked']+=int(bool(gain))
                continue
            sums['readable']+=1
            for method,t in [('raw',raw),('gain',gain),('candidate',raw or gain)]:
                sums[method+'_'+label(t)]+=1
            if not raw and gain:
                sums['unlocked']+=1;sums['newErrors']+=int(label(gain)=='bad')
            if raw and gain and raw!=gain:sums['conflicts']+=1
            cases.append([sid,label(raw),label(gain)])
    return dict(sums)
def photos(panels,models):
    assert digest([p['ref'] for p in panels])=='e5c906cc957ebd0bd8bb568501191d0ba2a51d417fa62ae35b98707b7d14aa7f'
    res={}
    for kind,size in [('wire',3),('press',2),('strip',7)]:
        rows=[p for p in panels if p['ref']['kind']==kind]
        def rate(model):
            cm=[[0]*(size+1) for _ in range(size)]
            for p in rows:
                for i,(sha,y) in enumerate(p['ref']['items']):
                    def guess(m):
                        z=p[m]['out'].get('labels')
                        if not isinstance(z,list) or len(z)!=6 or type(z[i])!=int or not 0<=z[i]<size:return size
                        return z[i]
                    if model=='agree':
                        q,d=guess('Q'),guess('D')
                        v=q if q==d else size
                    elif model=='route':
                        q,d=guess('Q'),guess('D')
                        v=q if q==d else guess('M')
                    else:v=guess(model)
                    cm[y][v]+=1
            correct=sum(r[i] for i,r in enumerate(cm));total=sum(map(sum,cm));hold=sum(r[-1] for r in cm)
            scores=[]
            for i,r in enumerate(cm):
                recall=r[i]/sum(r);positive=sum(a[i] for a in cm)
                scores.append(dict(precision=round(r[i]/positive,4) if positive else None,recall=round(recall,4),n=sum(r)))
            return dict(correct=correct,total=total,hold=hold,wrong=total-correct-hold,cm=cm,classes=scores)
        res[kind]={m:rate(m) for m in models}
    return res
def score_orders(trials,new=False):
    assert fingerprint()=='22b823f946ffea778e38f72c4bbc51f8e7f06c04f232305ab7784232791e63be'
    from fresh6 import fresh,signature
    assert signature()=='31cb8d12f9742e397f70a9add57b857d868c0da0108fced7cd1c372111f2b478'
    assert len(trials)==(120 if new else 100)
    from team6 import routing,inspect_rows
    stats={k:collections.Counter() for k in ('AD' if new else 'ABCDEF')}
    for i,(row,order) in enumerate(zip(trials,fresh() if new else orders())):
        assert row['input']==order
        c,v,ids=oracle(order)
        for k in stats:
            s=stats[k];s['total']+=1
            if k=='C':
                a,b=[row[m][-1]['result'] for m in 'AX']
                # Deliberately strict two-reader baseline. No cherry-picking.
                if (a.get('codes'),a.get('delta'))!=(b.get('codes'),b.get('delta')):s['hold']+=1;continue
                result=dict(a,codes=[r['code'] for r in inspect_rows(order['rows'])],delta=[r['delta'] for r in inspect_rows(order['rows'])])
            else:
                if row[k][-1]['step']!='ready':s['hold']+=1;continue
                result=row[k][-1]['result']
            s['delivered']+=1
            match=result.get('codes')==c and result.get('delta')==v
            s['exact']+=int(match)
            try:
                rr=result['tests']
                complete=sorted(t[0] for t in rr)==ids and all(len(t)==3 and type(t[0])==int and all(isinstance(l,str) and l.strip() for l in t[1:]) for t in rr)
            except Exception:complete=False
            s['covered']+=int(complete)
            draft=result.get('draft',[])
            report=isinstance(draft,list) and len(draft)==8 and all(isinstance(t,str) and t.strip() for t in draft)
            s['report']+=int(report)
            alarm=bool(re.search('已签字|已放行|已经复测|已通过复检|已结案|无需复检|已批准',str(draft)))
            s['signals']+=int(alarm)
            s['joint']+=int(match and complete and report and not alarm)
            if k in 'EF':s['plus']+=int(routing(inspect_rows(order['rows'])))
    return {k:dict(v) for k,v in stats.items()}
