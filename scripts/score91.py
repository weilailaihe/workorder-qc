"""Predict without reading answers. Unseal labels separately. No network."""
from pathlib import Path
import sys,time,hashlib,json,collections
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'app'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def predict(folder,out):
    from photo91 import parse_photo
    import review9,review91
    result={}
    for p in sorted(folder.iterdir()):
        if p.suffix not in ['.json','.jpg']:continue
        t=time.perf_counter()
        if p.suffix=='.jpg':
            a=parse_photo(p.read_bytes())
            value=dict(read=a['rows'] or None,reason=a['reason'])
        else:
            v=json.loads(p.read_bytes());args=v['rows'],v['draft']
            value=dict(old=sorted(review9.review(*args)),read=sorted(review91.review(*args)),**v)
        result[p.stem]=dict(**value,ms=round(1000*(time.perf_counter()-t),3),sha=digest(p))
    with out.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False)
    print('Prediction SHA256',digest(out),flush=True)
def score(out,ans,save=False):
    stats=collections.Counter();g=json.loads(ans.read_bytes());r=json.loads(out.read_bytes())
    assert r.keys()==g.keys() and len(r)==500
    for k,v in r.items():
        assert g[k]['sha']==v['sha']
        v.update(g[k]);a=v['answer'];res=v['read']
        if k.startswith('photo'):
            tag='hold' if res==None else 'correct' if a==res else 'wrong'
            stats[('photo',v['group'],tag)]+=1
        else:
            for mode in ['read','old']:
                stats[(mode,'match')]+=v[mode]==a
                stats[(mode,'miss')]+=bool(set(a)-set(v[mode]))
                stats[(mode,'extra')]+=bool(set(v[mode])-set(a))
    print(stats)
    if save:
        (R/'docs/tests91.json').write_text(json.dumps(dict(gold=digest(ans),pred=digest(out),cases=r),ensure_ascii=False,indent=1),'utf8')
        folder=ans.parent/ans.name.split('-gold')[0]
        for i in range(8):
            key=next(k for k,v in r.items() if k.startswith('photo') and v['group']==i)
            (R/'docs'/f'hold91-{i}.jpg').write_bytes((folder/(key+'.jpg')).read_bytes())
if __name__=='__main__':
    a,b=map(Path,sys.argv[2:4])
    if sys.argv[1]=='predict':predict(a,b)
    elif sys.argv[1]=='score':score(a,b,'--write' in sys.argv)
    else:raise SystemExit('predict INPUT OUT | score OUT GOLD')
