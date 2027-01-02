"""Known first test only. Do not add to the new evaluation."""
from validate import stats,engine
from protocol import *
import collections,importlib.util
def run():
 f=H/'first/proof';a,q,p=[get(f/(z+'.json'))for z in ('answers','questions','predictions')]
 x=engine([dict(order=o,answer=r['direct'],review=r['review'])for o,r in zip(q,p)])
 z=stats(a,[dict(**v,direct=b['direct'])for v,b in zip(x,p)])
 res={k:z[k]for k in ['offline','online','paired','exact']}
 spec=importlib.util.spec_from_file_location('historical',H/'first/shift.py')
 earlier=importlib.util.module_from_spec(spec);spec.loader.exec_module(earlier)
 data=get(f/'shift-attempts.json')
 for m in ['16','256']:
    out=collections.Counter()
    for v in data:
        if v['m']!=m:continue
        i=v['i']
        prompt,g=earlier.make(q,i,m,p[i]['line'])
        assert hashlib.sha256(prompt.encode()).hexdigest()[:32]==v['receipt']['digest']
        try:
            r=json.loads(v['response'])
            if isinstance(r,list)and len(r)==1 and isinstance(r[0],list):r=r[0]
            if len(r)!=2:continue
            out['accepted']+=1
            if g==r[0]:
                out['match']+=1
                if r[1]==a[i]['y']:out['correct']+=1
        except Exception:continue
    res[m]=dict(out)
 print(compact(res))
 return res
if __name__=='__main__':run()
