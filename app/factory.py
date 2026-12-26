"""CR7-DET, Jiang & Wang (2024), doi:10.5281/zenodo.14264153, CC BY 4.0."""
import numpy as np,cv2,zipfile,json,re,io,sys,base64
from pathlib import Path
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import average_precision_score
from sklearn.metrics.pairwise import cosine_similarity
from threadpoolctl import threadpool_limits
root=Path(__file__).parent
def decode(b):
    return cv2.imdecode(np.frombuffer(b,np.uint8),0)
def features(g):
    if g is None or g.shape!=(400,400):raise ValueError('须为400×400单通道钢板特写')
    a=cv2.resize(g,(200,200),interpolation=cv2.INTER_AREA).astype('float32')
    f=[]
    for sig in [1,4,14]:
        sm=cv2.GaussianBlur(a,(0,0),sig)
        diff=a-sm
        gx=cv2.Sobel(sm,cv2.CV_32F,1,0)
        gy=cv2.Sobel(sm,cv2.CV_32F,0,1)
        mag,ang=cv2.cartToPolar(gx,gy)
        bins=(ang*12/np.pi).astype(int)%12
        hist=np.bincount(bins.ravel(),weights=mag.ravel()**2,minlength=12)
        hist=hist/(hist.sum()+1e-9)
        f.extend(hist)
        f.extend(sorted(hist)[-3:])
        for v in (diff,mag,gx,gy):
            f.extend([v.std(),v.min(),v.max()])
            f.extend(np.percentile(v,[.1,1,99,99.9]))
        for x in (diff,-diff,mag):
            for axis in (0,1):
                m=x.mean(axis=axis)
                f.extend([m.std(),m.max(),m.max()/(1e-5+x.std())])
            for cut in (2,4):
                mask=(x>x.mean()+cut*x.std()).astype(np.uint8)
                contours=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]
                shapes=[cv2.minAreaRect(c)[1] for c in contours if len(c)>=2]
                l,w=max(((max(b),min(b)) for b in shapes),default=(0.,0.))
                f.extend([len(shapes),l,w,l/(w+1),sum(max(b)>30 for b in shapes)])
    return np.array(f,dtype='float32')
def load():
    with zipfile.ZipFile(root/'CR7-DET.zip') as z:
        paths=[k for k in sorted(z.namelist()) if k.endswith('.jpg')]
        imgs=[];labels=[];splits=[];names=[];seen=set()
        for k in paths:
            g=decode(z.read(k))
            assert g.shape==(400,400)
            raw=g.tobytes()
            if raw in seen:continue
            seen.add(raw)
            cats={int(l.split()[0]) for l in z.read(k.replace('/image/','/label/')[:-4]+'.txt').splitlines() if l.strip()}
            num=int(re.search(r'(\d+)\.jpg$',k)[1])
            last=540 if k.split('/')[-1].startswith('pits') else 600
            splits.append(0 if num<=.6*last else 1 if num<=.8*last else 2)
            labels.append(int(5 in cats));names.append(k);imgs.append(cv2.resize(g,(32,32),interpolation=cv2.INTER_AREA).ravel())
        a=np.asarray(imgs,dtype='float32');a-=a.mean(axis=1,keepdims=True)
        split=np.array(splits)
        valid=split>=0
        with threadpool_limits(limits=2):
            for part in (1,2):
                ii=np.where(split==part)[0]
                near=cosine_similarity(a[ii],a[split<part]).max(axis=1)
                valid[ii[near>=.98]]=False
        keep=np.where(valid)[0]
        print('kept',len(keep),'removed',len(paths)-len(keep),flush=True)
        return np.array(names)[keep],np.array(labels)[keep],split[keep]
def train():
    names,y,split=load()
    X=[];baseline=[]
    with zipfile.ZipFile(root/'CR7-DET.zip') as z:
        for i,k in enumerate(names):
            if i%500==0:print('features',i,flush=True)
            g=decode(z.read(k));X.append(features(g))
            mask=cv2.morphologyEx(g,cv2.MORPH_BLACKHAT,np.ones((15,15),np.uint8))
            boxes=[cv2.minAreaRect(c)[1] for c in cv2.findContours((mask>45).astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]]
            baseline.append(int(any(max(x)>60 and max(x)>7*max(min(x),1) for x in boxes)))
    X=np.array(X)
    np.savez_compressed(root/'factory-train.npz',X=X[split==0],y=y[split==0])
    model=fit()
    scores=model.predict_proba(X)[:,1]
    val=split==1;test=split==2
    threshold=max(t/100 for t in range(101) if np.mean(scores[val & (y==1)]>=t/100)>=.90)
    def stats(pred,part):
        b=y[part];p=pred[part];tp=int(sum(b*p));fp=int(sum((1-b)*p));fn=int(sum(b*(1-p)))
        return dict(n=len(b),tp=tp,fp=fp,fn=fn,tn=len(b)-tp-fp-fn,precision=round(tp/max(1,tp+fp),4),recall=round(tp/max(1,tp+fn),4))
    results=dict(threshold=threshold,split=np.bincount(split).tolist(),baseline=stats(np.array(baseline),test),validation=stats(scores>=threshold,val),test=stats(scores>=threshold,test),AP=round(float(average_precision_score(y[test],scores[test])),4))
    print(results,flush=True)
    results['rows']=[dict(name=Path(names[i]).name,y=int(y[i]),score=float(scores[i]),old=int(baseline[i])) for i in np.where(test)[0]]
    (root/'factory.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
def fit():
    with np.load(root/'factory-train.npz',allow_pickle=False) as a:
        return ExtraTreesClassifier(n_estimators=240,min_samples_leaf=2,class_weight='balanced',random_state=49,n_jobs=3).fit(a['X'],a['y'])
if __name__=='__main__':train()

