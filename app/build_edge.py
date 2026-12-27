"""Build the local browser detector from the original chronological paired split."""
from pathlib import Path
import numpy as np,zipfile,json,base64,cv2
from sklearn.ensemble import ExtraTreesClassifier
from paired import load,photos
def features(g):
    h,w=g.shape
    assert (h,w)==(250,1100)
    t=g.reshape(10,25,22,50).transpose(0,2,1,3).reshape(220,1250).astype(np.float64)
    return np.column_stack((t.mean(1),t.std(1),(t>150).mean(1)*255)).ravel()
def pack(t):
    return [[int(i),round(v,8),int(l),int(r),round(float(x[0,-1]),7)] for i,v,l,r,x in zip(t.feature,t.threshold,t.children_left,t.children_right,t.value)]
def main():
    root=Path(__file__).parent
    meta=load();images=[]
    with zipfile.ZipFile(root/'pairs.zip') as z:
        for row in meta:images.append(np.hstack(photos(row['id'],z)))
    f=np.array([features(g) for g in images]); y=np.array([r['y'] for r in meta])
    tr,cal,te=[np.array([r['split']==s for r in meta]) for s in ('train','cal','test')]
    model=ExtraTreesClassifier(n_estimators=80,max_depth=9,min_samples_leaf=2,random_state=912,class_weight='balanced').fit(f[tr],y[tr])
    pro=model.predict_proba(f)[:,1]
    th=max(i/100 for i in range(101) if np.mean(pro[cal&(y==1)]>=i/100)>=.95)
    a=f[tr].mean(0); b=np.maximum(4,f[tr].std(0))
    drift=lambda x:np.sqrt(np.mean(((x-a)/b)**2,axis=-1))
    threshold=float(np.quantile(drift(f[cal]),.95,method='higher'))
    flag=drift(f[te])>threshold
    truth=y[te]==1;pred=pro[te]>=th
    stats=dict(n=int(sum(te)),tp=int(sum(truth&pred)),fn=int(sum(truth&~pred)),fp=int(sum(~truth&pred)),tn=int(sum(~truth&~pred)),drift=int(sum(flag)),normal=int(sum(~truth)),training=int(sum(tr)),calibration=int(sum(cal)))
    example={}
    for i,row in enumerate(meta):
        if row['id'] in ['P003','P127','P252']:
            example[row['id']]=dict(data=base64.b64encode(cv2.imencode('.png',images[i])[1]).decode(),score=float(pro[i]),drift=float(drift(f[i])))
    data=dict(trees=[pack(q.tree_) for q in model.estimators_],threshold=th,mean=a.tolist(),scale=b.tolist(),limit=threshold,examples=example,stats=stats)
    (root.parent/'docs'/'edge.js').write_text('globalThis.edge='+json.dumps(data,separators=(',',':'))+';\n',encoding='utf8')
    print(stats,th,threshold,[(k,v['score'],v['drift']) for k,v in example.items()])
if __name__=='__main__':main()

