"""Leave one complete machine out. No target labels at inference in the main comparison."""
from pathlib import Path
import json,math,collections,hashlib
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
root=Path(__file__).parent
def ordered(r):
    m,month,yr,op,seq=r['id'].split('/')[1].split('_')
    return int(yr),{'Feb':2,'Aug':8}[month],seq
def rank(values,labels,keys):
    idx=sorted(range(len(values)),key=lambda i:(-values[i],keys[i]))
    k=math.ceil(len(idx)/5);r=np.empty(len(idx),int);r[idx]=np.arange(1,len(idx)+1)
    return r,k
def run(extra=False):
    raw=json.loads((root/'cnc-features.json').read_text())
    if extra:raw+=json.loads((root/'cnc-extra.json').read_text())
    groups=collections.defaultdict(list)
    for r in raw:groups[r['hash']].append(r)
    rows=[v[0] for v in groups.values() if len({r['y'] for r in v})==1]
    X=np.array([r.pop('x') for r in rows]);y=np.array([r['y'] for r in rows]);machines=np.array([r['m'] for r in rows]);ops=np.array([r['op'] for r in rows])
    assert np.isfinite(X).all() and X.shape[1]==228
    ref=np.zeros(len(rows),bool);Z=np.zeros_like(X)
    for m in np.unique(machines):
        for op in np.unique(ops):
            same=(machines==m)&(ops==op)
            if not same.any():continue
            j=sorted(np.where(same&(y==0))[0],key=lambda i:ordered(rows[i]))[:10]
            assert len(j)==10
            ref[j]=True
            Z[same]=(X[same]-np.median(X[j],axis=0))/np.maximum(.08,np.std(X[j],axis=0))
    for i,r in enumerate(rows):
        r['ref']=bool(ref[i])
        r['key']=hashlib.sha256(('cnc-'+r['hash']).encode()).hexdigest()[:10]
    def fit(tr,te,V):
        return ExtraTreesClassifier(n_estimators=300,min_samples_leaf=2,class_weight='balanced',random_state=519,n_jobs=2).fit(V[tr],y[tr]).predict_proba(V[te])[:,1]
    original=np.isin(ops,'OP01 OP02 OP04 OP07 OP10'.split())
    for m in np.unique(machines):
        tr=(machines!=m)&original;te=(machines==m)&(~original if extra else original)
        main=fit(tr,te,X);relative=fit(tr&~ref,te&~ref,Z)
        for i,x in zip(np.where(te)[0],main):rows[i]['ai']=float(x)
        for i,x in zip(np.where(te&~ref)[0],relative):rows[i]['rel']=float(x)
        for op in np.unique(ops[te]):
            source=tr&(y==0)
            if not extra:source=source&(ops==op)
            center=np.median(X[source,:3],axis=0)
            scale=np.maximum(np.median(abs(X[source,:3]-center),axis=0),.05)
            for i in np.where(te&(ops==op))[0]:
                rows[i]['base']=float(np.linalg.norm((X[i,:3]-center)/scale))
    if extra:
        rows=[r for r,g in zip(rows,original) if not g]
        ops=ops[~original]
    results={}
    for mode,field in [('base','base'),('ai','ai'),('fixed','ai'),('rel','rel')]:
        results[mode]={}
        for m in np.unique(machines):
            seen=[]
            for op in np.unique(ops):
                cur=[r for r in rows if r['m']==m and r['op']==op and (mode in ['base','ai'] or not r['ref'])]
                ranks,limit=rank([x[field] for x in cur],[x['y'] for x in cur],[x['key'] for x in cur])
                for r,v in zip(cur,ranks):
                    r[mode+'Rank']=int(v);r[mode+'Top']=bool(v<=limit);seen.append((r['y'],v<=limit))
            a=[int(sum(x==i and u==j for x,u in seen)) for i,j in [(1,1),(1,0),(0,1),(0,0)]]
            results[mode][m]=dict(zip(['tp','fn','fp','tn'],a))
        print(mode,results[mode],np.sum([list(x.values()) for x in results[mode].values()],axis=0))
    print('duplicates or conflicting',len(raw)-len(y))
    (root/('station-extra.json' if extra else 'station.json')).write_text(json.dumps(dict(excluded=len(raw)-len(y),metrics=results,rows=rows),separators=(',',':')),encoding='utf8')
if __name__=='__main__':
    import sys
    run('--extra' in sys.argv)

