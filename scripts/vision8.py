"""Exploratory same-split visual challenge. Selection uses training data only."""
from wire72 import *
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler,normalize
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from vision7 import run
from steel72 import normalized
import argparse

def local(raw):
    rgb=cv2.imdecode(np.frombuffer(raw,np.uint8),1).astype('float32')
    b,g,r=cv2.split(rgb)
    sleeve=((r-g>94)&(r-b>80))|((g-b>75)&(r-b>95))
    rows=np.flatnonzero(np.convolve((sleeve.sum(1)>10).astype(float),np.ones(18),'same')>10)
    coat=rows[0] if len(rows) else len(b)
    t=(r-g)*.7+(r-b)*.3
    light=cv2.cvtColor(rgb,cv2.COLOR_BGR2GRAY)
    f=[]
    for threshold in (8,15,22):
        mask=((t>threshold)&(r>58)).astype('uint8')
        mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((7,3),np.uint8))
        mass=mask.sum(1)
        span=np.flatnonzero(mass[:coat]>8)
        if not len(span) or span[-1]-span[0]<75:
            f.extend([0.]*54);continue
        a,h=span[0],span[-1]-10
        m=mask[a:h];mass=mass[a:h];width=max(np.median(mass),1)
        left=m.argmax(1);right=m.shape[1]-1-m[:,::-1].argmax(1)
        y=np.where(mass>width*.62)[0]
        start=y[0] if y.size else 0
        f.extend([start/len(m),np.mean(mass[:25])/width,np.mean(mass<.5*width),np.max((right-left)/width)])
        for line in [left,right,mass]:
            v=cv2.medianBlur(line.astype('float32')[:,None],5).ravel()
            for k in [4,12]:
                slope=(v[k:]-v[:-k])/width
                step=(slope[k:-k]-.5*(slope[:-2*k]+slope[2*k:]))
                mid=step[10:-7]
                f.extend([mid.max(),-mid.min(),np.max(np.abs(mid))/(np.median(np.abs(mid))+.001),np.percentile(np.abs(mid),98),np.std(mid)])
        roi=light[a:h]
        for w in [3,7]:
            diff=(roi-cv2.blur(roi,(w,25)))*cv2.erode(m,np.ones((2,3),np.uint8))
            for direction in [1,-1]:
                peaks=cv2.blur(direction*diff,(w,3))[16:-10].max(1)
                f.extend(np.percentile(peaks,[25,75,95,99,100]))
    return f

def wires(path):
    old=json.loads((D/'wire71.json').read_bytes())['records']
    ix={v['sha']:j for j,v in enumerate(old)}
    X={}
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if '/test/' not in n or not n.endswith('.jpg'):continue
            raw=z.read(n);i=ix.get(hashlib.sha256(raw).hexdigest())
            if i is None:continue
            X[i]=features(raw)+endpoint(raw)+local(raw)
    assert len(X)==300
    x=np.array([X[i] for i in range(300)])
    labels=np.array([o['y'] for o in old]);out=[None]*len(labels)
    for fold in range(5):
        val=[i for i,d in enumerate(old) if d['fold']==fold]
        tr=[i for i in range(300) if all(labels[i]!=labels[j] or abs(old[i]['rank']-old[j]['rank'])>2 for j in val)]
        x0,x1=x[tr],x[val];y=labels[tr]
        def fit(y):
            models=[ExtraTreesClassifier(n_estimators=450,class_weight='balanced',random_state=853+fold,n_jobs=2),
                RandomForestClassifier(n_estimators=220,class_weight='balanced',random_state=11+fold,n_jobs=2),
                make_pipeline(StandardScaler(),SVC(kernel='rbf',C=4,probability=True,random_state=918+fold,class_weight='balanced'))]
            return np.mean([m.fit(x0,y).predict_proba(x1) for m in models],axis=0)
        three=fit(y);abnormal=fit((y!=0).astype(int))[:,1]
        for i,p,q in zip(val,three,abnormal):
            out[i]=dict(sha=old[i]['sha'],fold=fold,y=int(labels[i]),guess=int(p.argmax()),scores=p.round(5).tolist(),risk=round(float(q),5))
    cm=confusion_matrix(labels,[o['guess'] for o in out]).tolist()
    print('wire',cm,flush=True)
    (D/'wire8.json').write_text(json.dumps(dict(cm=cm,records=out),separators=(',',':')),'utf8')

def steel(path,neu):
    X,Y,n,ids=run(path,neu,True)
    fit=np.arange(n)%10>=2
    tr=np.where(fit)[0];va=np.where(~fit)[0]
    val=[]
    for power in [.45,1]:
        for c in [3,15,65]:
            _,_,z=normalized(X[np.r_[tr,va]],len(tr))
            z=normalize(np.sign(z)*np.abs(z)**power)
            model=SVC(C=c,gamma=.65,class_weight='balanced').fit(z[:len(tr)],Y[tr])
            val.append((int((model.predict(z[len(tr):])==Y[va]).sum()),power,c))
    _,power,c=max(val)
    m,sd,z=normalized(X,n)
    z=normalize(np.sign(z)*np.abs(z)**power)
    svm=SVC(C=c,gamma=.65,class_weight='balanced').fit(z[:n],Y[:n])
    out=dict(sd=sd.tolist(),mean=m.tolist(),gamma=.65,power=power,
        support=svm.support_vectors_.round(8).tolist(),counts=svm.n_support_.tolist(),
        coef=svm.dual_coef_.round(9).tolist(),intercept=svm.intercept_.tolist())
    (D/'svm8.json').write_text(json.dumps(out,separators=(',',':')),'utf8')
    import subprocess
    verify=subprocess.run(['node','-e',"""const {vote8}=require('./svm8.js'),m=require('./svm8.json');
      const x=JSON.parse(require('fs').readFileSync(0,'utf8'));
      console.log(JSON.stringify(x.map(f=>vote8(f,m).label)))"""],cwd=D,input=json.dumps(X[n:n+len(ids)].tolist()),capture_output=True,text=True,check=True)
    guess=svm.predict(z[n:n+len(ids)]);cm=confusion_matrix(Y[n:],guess)
    assert guess.tolist()==json.loads(verify.stdout)
    print('steel',val,cm.trace(),cm.tolist(),flush=True)
    data=[dict(sha=k,y=int(a),guess=int(b)) for k,a,b in zip(ids,Y[n:],guess)]
    (D/'steel8.json').write_text(json.dumps(dict(cm=cm.tolist(),records=data,selection=val),separators=(',',':')),'utf8')
if __name__=='__main__':
    if sys.argv[1]=='wire':wires(sys.argv[2])
    elif sys.argv[1]=='steel':steel(*sys.argv[2:])
