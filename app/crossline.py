"""Run offline. Source revision adf880814dbd365c73fc3643019272b5637fecc2; no repository code is imported."""
from external import stats,normalize
from factory import root,features,decode,fit,ExtraTreesClassifier,cv2,np,zipfile,json,threadpool_limits,cosine_similarity
from pathlib import Path
import hashlib,collections
def prep(g):
    return features(cv2.resize(g,(400,400),interpolation=cv2.INTER_NEAREST))
def model(X,y):
    return ExtraTreesClassifier(n_estimators=240,min_samples_leaf=2,class_weight='balanced',random_state=49,n_jobs=3).fit(X,y)
def main():
    cv2.setNumThreads(1)
    d=json.loads((root/'external.json').read_text())
    src=[x for x in d['rows'] if x['split']=='fit']
    assert len(src)==360 and d['adapted']['t']==.45
    ng=[decode((root/'NEU-CLS'/x['file']).read_bytes()) for x in src]
    baseline=model(np.stack([prep(x) for x in ng]),np.array([x['y'] for x in src]))
    assert np.allclose(baseline.predict_proba(np.stack([prep(x) for x in ng[:25]]))[:,1],[x['local'] for x in src[:25]],atol=1e-6)
    with zipfile.ZipFile(root/'xsdd-original.zip') as z:
        rev=z.comment.decode()
        assert rev=='adf880814dbd365c73fc3643019272b5637fecc2'
        files=sorted(k for k in z.namelist() if '/X-SDD/datas/' in k and Path(k).suffix.lower() in ('.jpg','.png','.jpeg','.bmp'))
        images=[decode(z.read(f)) for f in files]
    types=[Path(n).parent.name for n in files]
    y=np.array([int(t=='surface scratch') for t in types])
    assert len(files)==1360 and sum(y)==134
    print(collections.Counter(g.shape for g in images),flush=True)
    groups=np.zeros(len(y),int)
    for lbl in sorted(set(types)):
        idx=[i for i,x in enumerate(types) if x==lbl]
        for j,i in enumerate(idx):groups[i]=0 if j<len(idx)//5 else 1 if j<2*len(idx)//5 else 2
    thumb=np.stack(list(map(normalize,images)))
    keep=np.ones(len(y),bool);seen=set()
    with threadpool_limits(limits=2):
        near=cosine_similarity(thumb,np.stack(list(map(normalize,ng)))).max(axis=1)
        keep[near>=.98]=False
        for i,g in enumerate(images):
            key=hashlib.sha256(g.tobytes()).digest()
            if key in seen:keep[i]=False
            seen.add(key)
        for j in (1,2):
            idx=np.where(groups==j)[0]
            keep[idx[cosine_similarity(thumb[idx],thumb[groups<j]).max(axis=1)>=.98]]=False
    tr,ca,te=[(groups==i)&keep for i in range(3)]
    print('groups',sum(tr),sum(ca),sum(te),'max',near.max(),flush=True)
    X=np.stack([prep(g) for g in images])
    s=baseline.predict_proba(X)[:,1]
    # New-site scores are reported separately. No X-SDD labels fitted to the prior model.
    n=model(X[tr],y[tr]).predict_proba(X)[:,1]
    t=max(i/100 for i in range(101) if np.mean(n[ca&(y==1)]>=i/100)>=.95)
    out={'revision':rev,'max_sim':float(near.max()),'counts':[int(sum(x)) for x in (tr,ca,te)],'all':stats(y,s,.45),'test':stats(y[te],s[te],.45),'refit':stats(y[te],n[te],t),'cal':stats(y[ca],n[ca],t)}
    print(out)
    out['rows']=[dict(file=Path(f).name,kind=types[i],y=int(y[i]),split=['fit','cal','test'][groups[i]] if keep[i] else 'excluded',fixed=round(float(s[i]),9),local=round(float(n[i]),9)) for i,f in enumerate(files)]
    (root/'crossline.json').write_text(json.dumps(out),encoding='utf8')
if __name__=='__main__':main()

