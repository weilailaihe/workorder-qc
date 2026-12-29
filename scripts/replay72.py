"""Offline verification of synthetic orders, paired comparisons and first-inspection drafts."""
import json,sys,hashlib,math,statistics
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
from protocol72 import cases,score,regression
from team6 import pack
import blind72,hold72,batch71,batch72,final72,evidence72
D=root/'docs'
def load(name):return json.loads((D/(name+'.json')).read_bytes())
def digest(x):return hashlib.sha256(pack(x).encode()).hexdigest()
def pct(n,d):return round(100*n/d,2)
def wilson(n,d):
    p=n/d;z=1.96
    midpoint=(p+z*z/(2*d))/(1+z*z/d)
    radius=z*((p*(1-p)+z*z/(4*d))/d)**.5/(1+z*z/d)
    return [round(100*(midpoint+i*radius),2) for i in (-1,1)]
def closed(events):
    if not events or events[-1].get('step')!='closed':return False
    assert [p.get('step') for p in events[:3]]==['retrieve','compute','confirmed']
    assert events[-1]['actions']==[['inspect','创建'],['process','签收'],['process','送审'],['review','退回'],['process','送审'],['review','归档']]
    assert '触限' in events[-1]['rejection']
    return True
def measure(events):
    done=[e[-1]['elapsed'] for e in events if closed(e)]
    return dict(count=len(events),closed=len(done),interval=wilson(len(done),len(events)),median=round(statistics.median(done),2),p90=sorted(done)[math.ceil(.9*len(done))-1])
def trial(raw):
    main=list(cases())
    assert digest(main)=='c73f3a4eb4f8fa635bb35a09ef696e477c8ac03b1141c13e63ecce7498fdc7a2'
    assert len(raw['trial'])==60 and len(raw['regression'])==30
    assert raw['cancel'][-1]['step']=='stop' and not any(e.get('traces') or 'draftId' in e for e in raw['cancel'])
    all_scores=[]
    for d,(case,gold) in zip(raw['trial'],main):
        assert d['input']==case
        assert d['live'][1]['rows']==case['rows']
        marks=[score(d[m],gold,'one') for m in ('base','calc')]+[score(d[m],gold,'writer') for m in ('duo','live')]+[score(d['live'],gold,'final')]
        # Same numerical, evidence coverage and structure checks. Sign-off checked separately.
        all_scores.append(marks)
    total=[[sum(m) for m in zip(*v)] for v in zip(*all_scores)]
    pairs=[]
    for i in range(1,5):
        gain=sum(not m[i-1][-1] and m[i][-1] for m in all_scores)
        loss=sum(m[i-1][-1] and not m[i][-1] for m in all_scores)
        pairs.append([gain,loss])
    for d,(case,gold) in zip(raw['regression'],regression()):
        assert d['input']==case
        if closed(d['live']):
            assert score(d['live'],gold,'final')[-1]
            assert d['live'][-2]['step']=='second' and d['live'][-2]['rev']==1
    return dict(totals=total,changes=pairs,marks=all_scores,live=measure([d['live'] for d in raw['trial']]),new=measure([d['live'] for d in raw['regression']]))
def audit(data,module,reviewer):
    gold={doc['id']:truth for doc,truth in module.documents()}
    assert len(gold)==200 and len(data)==len(list(module.batches()))
    out={a:[] for a in 'nsu'}
    for batch,docs in module.batches():
        entry=data[batch]
        answers=iter(entry.get('attempts',[]))
        def play(g):return next(answers,{}).get('output',{})
        results=reviewer.audit_group(docs,play)
        if 'result' in entry:assert results==entry['result']
        for r in results:
            k=r['id']
            raw=entry.get('attempts',[{}])[0].get('output',{}).get(k,{})
            first=raw.get('block') if isinstance(raw,dict) else None
            out[batch[0]].append(dict(id=k,gold=gold[k],raw=first,final=r['block'],match=gold[k]==r['block'],retry=r['retried'],human=r['needsHuman']))
    stats={}
    for k,items in out.items():
        success=sum(t['match'] for t in items)
        stats[k]=dict(n=len(items),raw=sum(isinstance(t['raw'],list) and sorted(t['raw'])==t['gold'] for t in items),hit=success,ci=wilson(success,len(items)),missing=sum(t['final'] is None for t in items),retry=sum(t['retry'] for t in items),failed=[t for t in items if not t['match']])
    orig={t['id']:t['final'] for t in out['n']}
    stats['different']=sum(t['final']!=orig[t['id']] for t in out['s'])
    return stats
def summarize(raw):
    a=trial(raw)
    assert digest(list(blind72.documents()))=='3014df0e91686f0747ddb95c005b9d238a6d6cd2f2c839670e03e51771889129'
    a['audit']=audit(raw['audit'],blind72,batch71)
    a['verify']=audit(raw['verify'],hold72,batch72)
    a['final']=audit(raw['final'],final72,evidence72)
    a['repeat']={}
    for key,entry in raw['repeat'].items():
        assert 'error' in raw['final'][key] and key.startswith('u')
        docs=dict(final72.batches())[key]
        answers=iter(entry.get('attempts',[]))
        second=evidence72.audit_group(docs,lambda _:next(answers,{}).get('output',{}))[0]
        gold={d['id']:g for d,g in final72.documents()}
        a['repeat'][key]=second['block']==gold[docs[0]['id']]
    a['unconfirmed']=len(raw['unconfirmed'])
    for key,events in raw['recovery'].items():
        i=int(key[1:])
        first=raw['trial' if key[0]=='A' else 'regression'][i]['live']
        assert not closed(first)
        if key[0]=='B' and first[-1].get('error')=='ReadTimeout':
            assert events[0]['step']=='second'
            assert closed(first[:-1]+events)
    w,p=load('wire72'),load('steel72')
    oldw,oldp=load('wire71'),load('vision7')
    for m,old in ((w,oldw['records']),(p,oldp['cases'])):
        assert [(t['sha'],t['y']) for t in old]==[(t['sha'],t['y']) for t in m['records']]
        for i,r in enumerate(m['cm']):
            assert r==[sum(t['guess']==j and t['y']==i for t in m['records']) for j in range(len(r))]
    a['photo']={}
    for kind,rows,model in [('wire',sorted([r for r in oldw['records'] if r['readable']],key=lambda r:(r['confidence'],r['sha']))[:60],w),('plate',sorted([r for r in oldp['cases'] if r['reject'] and r['close']],key=lambda r:r['sha']),p)]:
        samples=raw[kind];new={r['sha']:r['guess'] for r in model['records']}
        assert len(samples)==len(rows)
        for r,e in zip(rows,samples):assert r['sha']==e.get('sha',r['sha'])
        a['photo'][kind]=dict(n=len(rows),old=sum(r['y']==r['guess'] for r in rows),new=sum(r['y']==new[r['sha']] for r in rows),cloud=sum(r['y']==e.get('output',{}).get('label') for r,e in zip(rows,samples)))
    u=raw['usage']
    a['usage']=dict(attempts=len(u),ok=sum(t.get('ok',False) for t in u),tokens=sum(t.get('tokens',0) for t in u),estimate=round(sum(t.get('yuan',0) for t in u),7),byGroup=dict(Counter(t['group'] for t in u)))
    assert all(t.get('route')=='OpenCSG 主站' and t.get('http') and (not t.get('ok') or sum(t['usage'])==t['tokens']) for t in u)
    assert a['usage']['estimate']<=8.8
    return a
if __name__=='__main__':
    evidence=load('records72')
    a=summarize(evidence)
    assert a==load('summary72')
    print('PASS paired comparisons, 90 workflows, three sets of 200 reports, 934 image predictions, receipts',a['usage'])
