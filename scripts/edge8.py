"""Additional wire analysis. Same buffered folds. No substitution for the original trials."""
from vision8 import *
from pathlib import Path
def steps(raw):
    im=cv2.imdecode(np.frombuffer(raw,np.uint8),1).astype('float32')
    b,g,r=cv2.split(im)
    score=np.minimum(r-g,r-b)
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    out=[]
    for cut in (7,17,28):
        m=((score>cut)&(r>65)&(r-g<103)&(g-b<90)).astype(np.uint8)
        m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,4),np.uint8))
        good=np.flatnonzero(m.sum(1)>14)
        if not len(good):out.extend([0]*66);continue
        start=good[0]
        sleeve=((r-g>95)&(r-b>80))|((g-b>70)&(r-b>85))
        end=np.flatnonzero((sleeve.sum(1)>14)&(np.arange(len(m))>start+95))
        last=min(end[0] if len(end) else 1079,good[-1]+1)
        # White sleeves lose the copper hue near their leading edge.
        gap=np.flatnonzero(np.convolve((m.sum(1)<10).astype(float),np.ones(18),'same')[start+135:]>14)
        if len(gap):last=min(last,start+135+gap[0]-6)
        width=m.sum(1).astype(float)
        width=cv2.medianBlur(width.astype('float32')[:,None],5).ravel()
        full=np.median(width[start+20:last])
        aa=np.flatnonzero(width[start:last]>.63*full)
        st=start+(aa[0] if len(aa) else 0)
        out.extend([st-start,full, np.mean(width[start:st+1]),np.mean(width[start:st+1]<full*.5),np.percentile(width[st:last],90)/(full+.1),np.std(width[st:last])/(full+.1)])
        for edge in [-np.argmax(m,axis=1),-np.argmax(m[:,::-1],axis=1),width]:
            curve=cv2.medianBlur(edge.astype('float32')[:,None],3).ravel()
            for d in [6,14]:
                i=np.arange(st+2*d+3,last-2*d-4)
                if not len(i):out.extend([0]*10);continue
                a=curve[i-2*d];b0=curve[i-d];b1=curve[i-2]
                c1=curve[i+2];c=curve[i+d];e=curve[i+2*d]
                before=b0-a;after=e-c
                contrast=c1-b1-2*(before+after)/d
                steady=np.abs((b1-b0)-(1-2/d)*before)+np.abs((c-c1)-(1-2/d)*after)
                strength=contrast/(1+.21*steady+.15*np.abs(before-after))
                for v in (strength,-strength):
                    out.extend([np.max(v),np.max(v)/(full+1),np.percentile(v,99),np.max(v)/(np.percentile(np.abs(v),85)+.35),np.mean(v>3)])
    # Locate horizontal faces within the copper itself, away from the top and jacket.
    zone=cv2.erode((score>6).astype(np.uint8),np.ones((20,6),np.uint8))
    for d in (2,5,10):
        gy=gray[2*d:]-gray[:-2*d]
        for w in (4,10):
            strength=np.abs(cv2.blur(gy,(w,2)))*zone[d:-d]
            y=strength.max(1)
            out.extend(np.percentile(y,[90,98,99,99.8,100]))
    return list(np.nan_to_num(out))
def run_edge(path):
    old=json.loads((D/'wire71.json').read_bytes())['records']
    ix={v['sha']:j for j,v in enumerate(old)}
    rows={}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if '/test/' not in name or not name.endswith('.jpg'):continue
            raw=z.read(name);i=ix[hashlib.sha256(raw).hexdigest()]
            rows[i]=steps(raw)+features(raw)+endpoint(raw)
    x=np.array([rows[i] for i in range(300)])
    y=np.array([o['y'] for o in old]);out=[None]*len(y)
    for fold in range(5):
        val=[i for i,o in enumerate(old) if o['fold']==fold]
        train=[i for i in range(300) if all(y[i]!=y[j] or abs(old[i]['rank']-old[j]['rank'])>2 for j in val)]
        def predict(train,target):
            pred=[]
            for view in [x[:,:228],x]:
                model=ExtraTreesClassifier(n_estimators=400,n_jobs=3,random_state=41+fold,class_weight='balanced')
                pred.append(model.fit(view[train],target).predict_proba(view[val])[:,1])
            return np.mean(pred,axis=0)
        aux=[i for i in train if y[i]!=0]
        anybad=predict(train,y[train]>0)
        cut=predict(aux,y[aux]==1)
        for i,q,p in zip(val,anybad,cut):
            out[i]=dict(sha=old[i]['sha'],fold=fold,y=int(y[i]),risk=round(float(q),6),cut=round(float(p),6),guess=0 if q<.50 else 1 if p>=.45 else 2)
    cm=confusion_matrix(y,[v['guess'] for v in out]).tolist()
    print(cm)
    (D/'edge8.json').write_text(json.dumps(dict(cm=cm,records=out),separators=(',',':')),'utf8')
if __name__=='__main__':run_edge(sys.argv[1])
