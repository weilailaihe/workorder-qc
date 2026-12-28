"""Grouped out-of-fold screening. Rebuild with python scripts/wire71.py wires.zip."""
import cv2,hashlib,zipfile,sys,json
import numpy as np
from pathlib import Path
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import confusion_matrix
D=Path(__file__).resolve().parents[1]/'docs'
def features(raw):
    img=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
    if img is None or img.shape[0]!=1079 or not 60<=img.shape[1]<=600:raise ValueError('仅支持原始剥线数据集的纵向图块')
    b,g,r=cv2.split(img.astype(np.float32))
    # Find the top of the red sleeve. Suppress black padding and neutral background.
    sleeve=((r-g>94)&(r-b>80))|((g-b>75)&(r-b>95))
    metal=((r-g)>10)&(r-b>8)&(r>52)
    strong=(metal.sum(1)>12).astype(float)
    visible=np.flatnonzero(np.convolve(strong,np.ones(20),'same')>13)
    if not visible.size:raise ValueError('未找到铜丝')
    y=np.flatnonzero(np.convolve((sleeve.sum(1)>12).astype(float),np.ones(16),'same')>9)
    end=min(y[0] if y.size else len(img),visible[-1])-6
    active=np.flatnonzero(metal[:end].sum(1)>3)
    if not active.size or end-active[0]<100:raise ValueError('金属部分不足')
    start=active[0]
    mask=metal[start:end]
    h,w=mask.shape
    mass=mask.sum(1).astype(float)
    left=mask.argmax(1)
    right=w-1-mask[:,::-1].argmax(1)
    span=np.maximum(right-left+1,1)
    intensity=cv2.cvtColor(img[start:end],cv2.COLOR_BGR2GRAY).astype(float)
    width=np.median(span[h//2:3*h//4])+1
    row=np.arange(h)[:,None]
    col=np.arange(w)[None,:]
    part=(col>left[:,None])&(col<right[:,None])
    gradient=np.abs(cv2.Sobel(intensity,cv2.CV_32F if intensity.dtype==np.float32 else cv2.CV_64F,1,0))
    separated=((np.diff(mask.astype(float),axis=1)>0).sum(1))
    # Only relative geometry and changes in strand texture. No file ID, clock or background.
    output=[]
    for a in [span/width,mass/width,mass/span,separated,(part*gradient).sum(1)/span,((part)&(gradient>85)).sum(1),left/width,right/width]:
        arr=np.interp(np.arange(240)/240,np.arange(h)/h,a)
        smooth=cv2.GaussianBlur(arr[:,None],(1,9),1.2).ravel()
        dif=np.abs(smooth[4:]-smooth[:-4])
        line=np.polyval(np.polyfit(np.arange(len(arr)),arr,1),np.arange(len(arr)))
        diff=smooth-line
        output.extend(np.percentile(dif,[50,90,98,100]))
        output.extend(np.percentile(diff,[0,10,90,100]))
        output.extend([np.std(x) for x in np.array_split(diff,6)])
        output.extend([np.mean(x) for x in np.array_split(diff,6)])
        if len(output)<=120:output.extend(np.percentile(smooth,[10,50,90]))
    # Abrupt steps at the outside boundaries can mark a strand that stops
    # part-way. Subtract slow curvature; ignore the two natural wire ends.
    for side in [left,right]:
        flat=cv2.medianBlur(side.astype(np.float32)[:,None],5).ravel()
        for stride in (4,10,20):
            delta=flat[stride:]-flat[:-stride]
            drift=cv2.GaussianBlur(delta[:,None],(1,81),18).ravel()
            high=np.abs(delta-drift)[22:-16]
            output.extend([np.max(high),np.percentile(high,99),np.mean(high>3),np.max(high)/(np.median(high)+0.25)])
    # Identify strands ending inside the metal region rather than at its edges.
    lum=cv2.GaussianBlur(intensity,(5,5),1.1)
    for step in [3,7]:
        dy=np.abs(lum[step:]-lum[:-step])
        zone=(part[step:]&part[:-step]).astype(np.uint8)
        mask=cv2.erode(zone,np.ones((3,5),np.uint8))
        interior=(dy*mask)[23:-18]
        peaks=cv2.blur(interior,(7,3)).max(axis=1)
        output.extend([np.max(peaks),np.percentile(peaks,98),np.median(peaks),np.max(peaks)/(np.median(peaks)+1)])
    return output
def main(filename):
    records=[];x=[];seen=set()
    with zipfile.ZipFile(filename) as z:
        for label,folder in enumerate(['good','cut_strands','pulled_strands']):
            files=sorted((f for f in z.namelist() if '/test/'+folder+'/' in f and f.endswith('.jpg')),key=lambda s:s.split('_')[-1])
            for i,f in enumerate(files):
                raw=z.read(f);sig=hashlib.sha256(raw).hexdigest()
                assert sig not in seen;seen.add(sig)
                try:vec=features(raw)
                except ValueError:vec=None
                records.append(dict(sha=sig,y=label,fold=5*i//len(files),rank=i,readable=vec is not None))
                x.append(vec)
    labels=np.array([a['y'] for a in records])
    for k in range(5):
        hold=[i for i,d in enumerate(records) if d['fold']==k]
        train=[i for i,d in enumerate(records) if d['readable'] and all(d['y']!=records[j]['y'] or abs(d['rank']-records[j]['rank'])>2 for j in hold)]
        clf=ExtraTreesClassifier(n_estimators=240,min_samples_leaf=2,class_weight='balanced',random_state=710+k,n_jobs=2)
        clf.fit([x[i] for i in train],labels[train])
        valid=[i for i in hold if x[i]!=None]
        for i in hold:records[i].update(guess=3,confidence=0,review=True)
        for i,p in zip(valid,clf.predict_proba([x[i] for i in valid])):
            records[i].update(guess=int(p.argmax()),confidence=round(float(p.max()),5),review=bool(p.max()<.7))
    cm=confusion_matrix(labels,[a['guess'] for a in records],labels=range(4)).tolist()[:3]
    print(cm,'uncertain',sum(d['review'] for d in records))
    out=dict(cm=cm,records=records)
    if '--write' in sys.argv:(D/'wire71.json').write_text(json.dumps(out,separators=(',',':')),'utf8')
if __name__=='__main__':main(sys.argv[1])
