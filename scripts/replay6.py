"""Recompute counts from de-identified receipts without a network connection."""
from metrics6 import load,score_orders,photos,glare,collections
from review6 import evaluate,examples
from rubric6 import panel
def secondary(trials,jury):
    assert len(jury)==len(trials)==100
    total=collections.Counter()
    for i,r in enumerate(jury):
        keys,p=panel(i,trials[i]['input'],trials[i]);assert keys==r['keys']
        scores=r['out'].get('scores',[])
        if len(scores)!=len(keys) or len(keys)!=4 or any(type(s)!=list or len(s)!=5 or not all(x in [0,1] and type(x)==int for x in s[:4]) or not isinstance(s[4],str) or len(s[4])>30 or any(k in s[4] for k in '[]') for s in scores):continue
        total['valid']+=1
        for arm,s in zip(keys,scores):
            for j,k in enumerate(s[:4]):total[arm+str(j+1)]+=k
            total[arm]+=int(sum(s[:4])==4)
    return dict(total)
def vision(raw):
    data=load('photos6.json');net=load('steel6.json')
    assert len(set(raw['refs']))==7 and set(raw['refs']).isdisjoint(s['sha'] for s in net['cases'])
    def compare(kind,n,items):
        indices=[(entry,i,y) for entry in data if entry['ref']['kind']==kind for i,(h,y) in enumerate(entry['ref']['items'])]
        assert len(indices)==len(items)
        counts=collections.Counter()
        cm=[[0]*(n+1) for _ in range(n)]
        for (p,i,y),z in zip(indices,items):
            pre=p['M']['out']['labels'][i]
            if type(z)!=int or z not in range(n):z=n
            cm[y][z]+=1
            counts['correct']+=z==y
            counts['wrong']+=z!=y
            counts['fixed']+=pre!=y and z==y
            counts['lost']+=pre==y and z!=y
            counts['invalid']+=z==n
        return dict(counts,cm=cm)
    result={}
    if len(raw['steel'])==210:
        result['steel']=compare('strip',7,[x['out'].get('choice') for x in raw['steel']])
    if len(raw['wire'])==150:
        result['wire']=compare('wire',3,[v for x in raw['wire'] for v in (x['out']['labels'] if isinstance(x['out'].get('labels'),list) and len(x['out']['labels'])==2 else [None,None])])
    return result
def recompute():
    orig=load('trials6.json');new=load('fresh6.json')
    out=dict(orders=score_orders(orig),fresh=score_orders(new,True),secondary=secondary(orig,load('jury6.json')),glare=glare(load('glare6.json')))
    data=load('review6.json');assert data['cases']==list(examples())
    out['review']={m:evaluate(data[m]) for m in 'MD'}
    from unseen6 import paraphrases,rescore
    unseen=load('unseen6.json')
    assert unseen['cases']==list(paraphrases())
    out['unseen']={m:rescore(unseen,m)for m in 'DQ'}
    out['visual']=vision(load('compare6.json'))
    out['photos']=photos(load('photos6.json'),['D','Q','M','agree','route'])
    return out
if __name__=='__main__':
    import json
    print(json.dumps(recompute(),ensure_ascii=False,indent=2))
