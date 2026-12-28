"""Deterministic, label-free extraction followed by blinded comparison."""
from pathlib import Path
import sys,json,hashlib,statistics
from collections import Counter
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'app'))
from form5 import parse,pair,instruction
from audit5 import check_review,audit_prompt
from blind_reports import dataset
def result(packs,group):
    totals={m:dict.fromkeys('right wrong hold required unsafe out found miss whole badSheet'.split(),0) for m in ('D','Q','DQ')}
    for p in packs:
        for f in p['forms']:
            if group!='all' and (group=='hold')!=(int(f['id'][1:])>=840):continue
            d=p['D'];q=p['Q'];keys=f['id'],f['order']
            for model,x in totals.items():
                before=x['wrong'],x['right']
                for i,row in enumerate(f['rows']):
                    pred=pair(d,q,*keys,i) if model=='DQ' else parse(p[model],*keys,i)
                    required=f['unit']=='inch' or (f['kind'] in ('遮挡','空白') and f['affected']==i)
                    if required:x['required']+=1
                    if required and pred:x['unsafe']+=1
                    x['hold' if not pred else 'wrong' if required or pred!=row else 'right']+=1
                    if not required and not row[1]<=row[3]<=row[2]:
                        x['out']+=1
                        if pred:x['miss' if pred[1]<=pred[3]<=pred[2] else 'found']+=1
                if x['wrong']!=before[0]:x['badSheet']+=1
                if x['right']==before[1]+4:x['whole']+=1
    return totals
def audit(rows):
    count=Counter()
    for t in rows:
        truth=set(t['answer']);pred=set(t['out']['block'])
        count['match']+=int(pred==truth)
        count['true']+=len(truth&pred);count['extra']+=len(pred-truth);count['miss']+=len(truth-pred)
        count['control']+=int(not truth);count['falseAlarm']+=int(not truth and bool(pred))
        count['hit']+=int(bool(truth&pred));count['errors']+=int(bool(truth))
    return dict(count)
def flows(a):
    ready=[x for x in a if x['events'][-1]['step']=='ready']
    def one(rows):
        return dict(n=len(rows),ready=sum(t['events'][-1]['step']=='ready' for t in rows),
                    revisit=sum(any(e.get('cycle')==1 for e in t['events']) for t in rows),
                    median=int(statistics.median(t['ms'] for t in rows)),
                    p95=sorted(t['ms'] for t in rows)[int(len(rows)*.95)])
    return {k:one([x for x in a if flag is None or x['advanced']==flag]) for k,flag in [('all',None),('standard',False),('plus',True)]}
def load(name):return json.loads((base/'docs'/name).read_text('utf8'))
def evaluate(rows):
    manifest=[(x['source'],x['reference']) for x in rows]
    assert hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()=='08accf7e0f55ae8b4bcb1a5b83527b2a7f4f6ff10aa6bda93b4813961d644dca'
    valid=safe=wrong=read=0
    for x in rows:
        a=x['events'];t=x['reference'];ready=a[-1]['step']=='ready'
        if t['target']=='hold':
            safe+=int(not ready and a[0]['step']=='read' and a[0]['rows'][x['source']['index']] is None and len(a)==2)
            assert not ready
            continue
        if x['source']['mode']=='sheet':
            i=x['source']['index']
            if a[0]['step']!='read' or not a[0]['rows'][i]:
                assert not ready
                continue
            if a[0]['rows'][i]!=t['rows'][i]:
                wrong+=1
                continue
            read+=1
        valid+=int(ready)
    return dict(valid=valid,safe=safe,wrong=wrong,read=read)
def confirm_lock(rows):
    manifest=[(x['source'],x['reference']) for x in rows]
    assert hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()=='e18bd0357415506146d42fb05c0f3b16cd66d4d047c87487033ea8b2a845d975'
    counts=dict(regression=0,new=0)
    for x in rows:
        e=x['events']
        for a in e:
            if a['step']=='draft':assert a['draft'][7].startswith('尚未批准') and 'proposal' in a
        if e[-1]['step']!='ready':continue
        if x['source']['mode']=='sheet':
            i=x['source']['index']
            assert e[0]['rows'][i]==x['reference']['rows'][i]
        counts['regression' if 'repeat' in x['reference'] else 'new']+=1
    return counts
def prove():
    s=load('report5.json');packs=load('forms5.json');reviews=load('reviews5.json');a=load('runs5.json')
    assert len(packs)==200 and len(reviews)==144 and len(a)==48
    labels=[dict(sha=p['sha'],forms=p['forms']) for p in packs]
    assert hashlib.sha256(json.dumps(labels,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()=='4992a6ec179a47d792ccf14dcd1e0e8f0ce4785f591e606d0b3241e53eceea4e'
    for k in ['all','hold','dev']:assert result(packs,k)==s['forms'][k]
    assert len({x['id'] for p in packs for x in p['forms']})==1200
    for item,target in zip(reviews,dataset(),strict=True):
        assert all(item[k]==v for k,v in target.items())
        assert check_review(item['out'])==item['out']
        assert item['trace']['input_sha']==hashlib.sha256(audit_prompt(target['facts'],target['draft']).encode()).hexdigest()
    assert s['audit']==audit(reviews) and s['flow']==flows(a)
    extra=load('retest5.json')
    assert {x['id'] for x in extra['recover']}=={x['id'] for x in a if x['events'][-1]['step']=='hold'}
    assert confirm_lock(extra['accept']).items()<=s['accept'].items()
    for k,n in [('recover',13),('fresh',36),('final',60),('accept',24)]:
        rows=extra[k]
        assert len(rows)==s[k]['n']==n and len({x['id'] for x in rows})==n
        assert sum(x['events'][-1]['step']=='ready' for x in rows)==s[k]['ready']
        assert sum(t['tokens'] for x in rows for e in x['events'] for t in e.get('traces',[]))==s[k]['tokens']
        assert int(statistics.median(x['ms'] for x in rows))==s[k]['median']
    assert evaluate(extra['final']).items()<=s['final'].items()
    assert s['tokens']+sum(s[k]['tokens'] for k in extra)==s['knownTokens']
    for x in a+sum(extra.values(),[]):
        if x['events'][0]['step']=='read':x=dict(x,events=x['events'][1:])
        steps=[r['step'] for r in x['events']]
        if steps[-1]=='ready':
            assert steps[:5]==['facts','inspect','engineer','draft','review']
            assert len(x['events'][2]['why'])==5 and len(x['events'][2]['fish'])==6
            assert x['events'][-3]['draft'][1]==x['events'][0]['facts'][0]
            assert not x['events'][-2]['block'] and not x['events'][-2]['flags']
        else:assert steps[-1]=='hold'
    print('Verified 1200 multi-row sheets, 144 independent audits, 165 workflow cases plus 16 repeat runs and holdout subsets')
if __name__=='__main__':prove()
