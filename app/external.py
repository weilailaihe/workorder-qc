"""Independent hot-strip stress test. Author dataset required for a full rerun. No original image redistribution."""
from factory import *
from collections import Counter
import hashlib,time
def stats(y,s,t):
    p=s>=t;tp=int(sum((y==1)&p));fp=int(sum((y==0)&p));fn=int(sum((y==1)&~p));tn=int(sum((y==0)&~p))
    return dict(n=len(y),t=round(float(t),6),tp=tp,fp=fp,fn=fn,tn=tn,recall=round(tp/max(1,tp+fn),5),precision=round(tp/max(1,tp+fp),5))
def normalize(g):
    a=cv2.resize(g,(32,32),interpolation=cv2.INTER_AREA).ravel().astype('float32')
    return a-a.mean()
def run():
    cv2.setNumThreads(1)
    files=sorted((root/'NEU-CLS').glob('*.bmp'),key=lambda f:(int(f.stem.split('_')[1]),f.stem))
    assert len(files)==1800
    g=[decode(f.read_bytes()) for f in files]
    assert all(a.shape==(200,200) for a in g)
    y=np.array([int(f.stem.startswith('Sc_')) for f in files])
    part=np.array([int(i>=360)+int(i>=720) for i in range(len(files))])
    kept=np.ones(len(files),bool)
    seen=set()
    for i,a in enumerate(g):
        key=hashlib.sha256(a.tobytes()).digest()
        if key in seen:kept[i]=False
        seen.add(key)
    thumb=np.array(list(map(normalize,g)))
    with zipfile.ZipFile(root/'CR7-DET.zip') as z:
        ref=np.array([normalize(decode(z.read(n))) for n in z.namelist() if n.endswith('.jpg')])
    with threadpool_limits(limits=2):
        cross=cosine_similarity(thumb,ref).max(axis=1)
        kept[cross>=.98]=False
        for j in (1,2):
            idx=np.where(part==j)[0]
            m=cosine_similarity(thumb[idx],thumb[part<j]).max(axis=1)
            kept[idx[m>=.98]]=False
    print('partition',Counter(zip(part.tolist(),kept.tolist())),'max similarity',cross.max(),flush=True)
    X=[]
    for i,a in enumerate(g):
        X.append(features(cv2.resize(a,(400,400),interpolation=cv2.INTER_NEAREST)))
        if i%450==0:print(i,flush=True)
    X=np.array(X);s=fit().predict_proba(X)[:,1]
    tr,cal,te=[kept&(part==i) for i in range(3)]
    model=ExtraTreesClassifier(n_estimators=240,min_samples_leaf=2,class_weight='balanced',random_state=49,n_jobs=3).fit(X[tr],y[tr])
    b=model.predict_proba(X)[:,1]
    limit=max(t/100 for t in range(101) if np.mean(b[cal&(y==1)]>=t/100)>=.95)
    d=dict(cross_max=float(cross.max()),counts=[int(x.sum()) for x in [tr,cal,te]],full=[stats(y,s,t) for t in [.74,.43]],matched=[stats(y[te],s[te],t) for t in [.74,.43]],calibration=stats(y[cal],b[cal],limit),adapted=stats(y[te],b[te],limit))
    print(d)
    d['rows']=[dict(file=f.name,split=['fit','cal','test'][part[i]] if kept[i] else 'excluded',y=int(y[i]),fixed=round(float(s[i]),9),local=round(float(b[i]),9)) for i,f in enumerate(files)]
    (root/'external.json').write_text(json.dumps(d),encoding='utf8')
if __name__=='__main__':run()

