"""Verify the generated subset against its material, revision, and exclusion records."""
from sealing import *
from create_exam import candidates,STYLES,Random
from prompts import voice,reverse,faith
from material import lines
from collections import Counter
def check():
 verified()
 seal=get(F/'seal.json');qs=unlock('questions',seal['questions']);ans=unlock('answers',seal['answers'])
 seed=get(F/'freeze.json')['seed'];data=unlock('authoring',seal['authoring'])
 idx={a['seed']:(i,a)for i,a in enumerate(ans)}
 assert len(idx)==len(ans)
 receipts=data['receipts'];batches=data['batches'];assert len(receipts)==2*len(batches)
 count=Counter();ok=0
 seen=set()
 for j,b in enumerate(batches):
    ns=b['b'];a=candidates(seed,ns)
    src=[[x['product'],x['fact']]for x in a]
    par=lines(b['raw'],60);approved=faith(b['checked'],60)
    for p,r in zip([voice(src,STYLES[ns%len(STYLES)]),reverse([[z[1],p]for z,p in zip(src,par)])],receipts[j*2:j*2+2]):
        assert r['digest']==hashlib.sha256(p.encode()).hexdigest()[:32] and r['code']=='ok'
    for e,t,y in zip(a,par,approved):
        if t and y:ok+=1
        if e['seed'] in idx:
            assert t and y
            i,x=idx[e['seed']]
            assert i not in seen and all(x[k]==v for k,v in e.items())
            assert qs[i]['notes'][x['line']-1]['text']==t
            seen.add(i);count[e['kind'],e['y']]+=1
 assert len(count)==12 and set(count.values())=={200} and len(seen)==2400
 assert 60*len(batches)-2400==sum(data['excluded'].values())
 assert len(set(q['notes'][a['line']-1]['text']for q,a in zip(qs,ans)))==4800
 print(dict(raw=60*len(batches),aligned=ok,used=len(seen),excluded=data['excluded']))
if __name__=='__main__':check()
