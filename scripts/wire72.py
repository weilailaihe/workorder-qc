"""Exploratory reanalysis of the 300 wire images, with the same temporal buffers as 7.1."""
import cv2,hashlib,zipfile,sys,json
import numpy as np
from wire71 import D,features
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import confusion_matrix

def endpoint(raw):
    im=cv2.imdecode(np.frombuffer(raw,np.uint8),1)
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype('float32')
    b,g,r=cv2.split(im.astype('float32'))
    copper=((r-g>9)&(r-b>9)&(r>62))
    coat=((r-g>94)&(r-b>80))|((g-b>75)&(r-b>95))
    active=np.flatnonzero(np.convolve((copper.sum(1)>7).astype(float),np.ones(6),'same')>=4)
    end=np.flatnonzero(np.convolve((coat.sum(1)>12).astype(float),np.ones(16),'same')>9)
    start=active[0]
    stop=min(end[0] if end.size else len(r),active[-1])-6
    if stop-start<100:raise ValueError('金属段过短')
    out=[]
    def stats(v):
        out.extend(np.percentile(v,[50,90,98,99.5,100]))
        out.extend([v.max()/(np.median(v)+0.2),v.max()/(np.percentile(v,90)+0.2)])
    for mask in (copper,(r-b>17)&(r-g>7)&(r>58)):
        a=cv2.morphologyEx(mask.astype('uint8'),cv2.MORPH_CLOSE,np.ones((5,3),np.uint8))[start:stop]
        size=a.sum(1)
        width=max(np.percentile(size,65),8)
        x=np.arange(len(size))
        tip=np.flatnonzero(size>width*.62)
        out.extend([tip[0]/len(x) if len(tip) else 1,np.mean(size[:len(x)//6]/width),np.mean(size<width*.45)])
        left=a.argmax(1);right=a.shape[1]-1-a[:,::-1].argmax(1)
        for series in (size/width,left/width,right/width):
            v=np.interp(x,x[size>3],series[size>3])
            v=cv2.medianBlur(v.astype('float32')[:,None],5).ravel()
            for d in (3,7,14):
                # A cut side strand produces a sustained one-sided jump in width.
                slow=cv2.GaussianBlur(v[:,None],(1,0),sigmaX=1,sigmaY=2*d).ravel()
                jump=v[d:]-v[:-d]-(slow[d:]-slow[:-d])
                mid=jump[max(21,len(v)//12):-12]
                stats(np.abs(mid))
                out.extend([mid.max(),-mid.min()])
    # Isolate short horizontal end faces by subtracting local axial background.
    lum=gray[start:stop]
    zone=cv2.dilate(copper[start:stop].astype('uint8'),np.ones((13,3),np.uint8))
    for k in (5,11,21):
        base=cv2.blur(lum,(3,k))
        for change in (lum-base,base-lum):
            for wid in (3,7):
                peak=cv2.blur(change*zone,(wid,3))[18:-14].max(1)
                stats(np.maximum(peak,0))
    return out

def main(path):
    old=json.loads((D/'wire71.json').read_bytes())['records']
    ids={r['sha']:i for i,r in enumerate(old)}
    X={};seen=set()
    with zipfile.ZipFile(path) as z:
        for f in z.namelist():
            if '/test/' not in f or not f.endswith('.jpg'):continue
            raw=z.read(f);s=hashlib.sha256(raw).hexdigest()
            if s not in ids:continue
            i=ids[s];seen.add(i)
            try:X[i]=features(raw)+endpoint(raw)
            except (ValueError,IndexError):continue
    assert len(seen)==300
    y=np.array([d['y'] for d in old])
    results=[dict(sha=d['sha'],fold=d['fold'],y=d['y'],p=[0,0,0],guess=3) for d in old]
    for k in range(5):
        hold=[i for i,d in enumerate(old) if d['fold']==k]
        train=[i for i in X if all(y[i]!=y[j] or abs(old[i]['rank']-old[j]['rank'])>2 for j in hold)]
        train.sort()
        valid=[i for i in hold if i in X]
        clf=ExtraTreesClassifier(n_estimators=500,min_samples_leaf=1,class_weight='balanced',random_state=720+k,n_jobs=2)
        clf.fit([X[i] for i in train],y[train])
        for i,p in zip(valid,clf.predict_proba([X[i] for i in valid])):
            results[i].update(p=p.round(5).tolist(),guess=int(p.argmax()))
    matrix=confusion_matrix(y,[r['guess'] for r in results],labels=range(4)).tolist()[:3]
    print(matrix)
    for threshold in (.5,.6,.7,.8,.9):
        later=[r for r in results if r['p'][0]>=threshold]
        print(threshold,'deferred',len(later),'including abnormal',sum(r['y']!=0 for r in later))
    if '--write' in sys.argv:(D/'wire72.json').write_text(json.dumps(dict(cm=matrix,records=results),separators=(',',':')),'utf8')
if __name__=='__main__':main(sys.argv[1])
