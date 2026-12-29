"""Follow the copper bundle. Separate terminal protrusion and internal discontinuities."""
from wire81 import *
from sklearn.ensemble import ExtraTreesClassifier
def analyze(raw):
    a=cv2.imdecode(np.frombuffer(raw,np.uint8),1)
    b,g,r=cv2.split(a.astype('float32'))
    copper=(r-g>8)&(r-b>8)&(r>58)
    gray=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype('float32')
    t=cv2.Sobel(gray,cv2.CV_32F,1,0)
    width=copper.sum(1)
    # Localize the sleeve by the end of the high-frequency vertical texture.
    strength=cv2.blur(((np.abs(t)>33)*copper).sum(1).astype('float32')[:,None],(1,21)).ravel()
    valid=np.flatnonzero(strength>np.percentile(strength,93)*.34)
    if len(valid)<70:raise ValueError('需人工核对铜丝区域')
    top=valid[0];end=valid[-1]
    v=np.flatnonzero((strength[top+100:end]<np.percentile(strength,93)*.15))
    if len(v):end=top+100+v[0]
    mid=max(10,np.median(width[top:end]))
    y=np.flatnonzero(width[:end]>mid*.55)
    first=y[0] if len(y) else top
    start=first+int(mid*.30)+15;stop=end-15
    if stop-start<65:start=top+25;stop=end-10
    if stop-start<32:raise ValueError('需要清晰的铜丝段')
    f=[]
    for threshold in (5,13,20):
        m=((r-g>threshold)&(r-b>threshold)&(r>60)).astype('uint8')
        m=cv2.morphologyEx(cv2.medianBlur(m,3),cv2.MORPH_CLOSE,np.ones((7,3),np.uint8))
        mass=m.sum(1).astype(float);typ=max(1,np.median(mass[start:stop]))
        loc=[]
        for q in (.04,.09,.15,.25,.45,.60,.80):
            yy=np.flatnonzero(mass[:end]>max(2,typ*q));loc.append(yy[0] if yy.size else first)
        for j in range(6):f.extend([(loc[-1]-loc[j])/typ,(loc[5]-loc[j])/(end-top),loc[-1]-loc[j]])
        left=m.argmax(1);right=m.shape[1]-1-m[:,::-1].argmax(1)
        sel=np.arange(loc[2],stop)
        gap=(right-left+1-mass)[sel]/typ
        f.extend(np.percentile(gap,[50,85,95,99,100]) if len(gap) else [0]*5)
        interior=(right-left+1)[start:stop]
        f.extend(np.percentile(interior/typ,[1,50,99]))
    left=np.maximum(0,copper.argmax(1));right=copper.shape[1]-1-copper[:,::-1].argmax(1)
    center=cv2.GaussianBlur(((left+right)*.5)[:,None],(1,101),20).ravel()
    # Work in a deskewed strip whose copper width is roughly 88 pixels.
    scale=max(.4,mid/88);Y=np.arange(start,stop,scale,dtype=np.float32)
    xs=(np.interp(Y,np.arange(len(center)),center)[:,None]+np.arange(-85,85)[None,:]*scale).astype('float32')
    strip=cv2.remap(a,xs,np.broadcast_to(Y[:,None],xs.shape),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    lum=cv2.cvtColor(strip,cv2.COLOR_BGR2GRAY).astype('float32')
    zones=[]
    for sig in (.85,1.7,3.2):
        smooth=cv2.GaussianBlur(lum,(0,0),sig)
        dx=cv2.Sobel(smooth,cv2.CV_32F,1,0)
        dy=cv2.Sobel(smooth,cv2.CV_32F,0,1)
        for w in [5,11]:
            energy=cv2.blur(dx*dx,(w,31))
            beta=cv2.blur(dx*dy,(w,31))/(energy+60)
            residual=dy-np.clip(beta,-.6,.6)*dx
            for im in [cv2.blur(np.abs(residual),(w,3)),np.abs(cv2.blur(residual,(w,3))),cv2.blur(np.maximum(0,np.abs(dy)-np.abs(dx)*.5),(w,3))]:
                im[:5]=im[-5:]=0;im[:,:6]=im[:,-6:]=0
                zones.append(im/(np.mean(im)+.2))
                peak=im.max(1)
                f.extend(np.percentile(peak,[50,95,99,100]))
                f.extend([peak.max()/(np.median(peak)+.2),peak.max()/(np.percentile(peak,95)+.2)])
    score=np.mean(zones,0)
    y,x=np.unravel_index(score.argmax(),score.shape)
    f.extend([score.max(),score.max()/(np.percentile(score,99)+.1)])
    def patch(y,x,size):
        return cv2.getRectSubPix(strip,(size,size),(float(x),float(y)))[:,:,::-1].copy()
    return f,strip[:,:,::-1].copy(),patch(y,x,80),patch(y,x,146),[round(float(xs[y,x])),round(float(Y[y]))]
def run(path,weights,folder):
    rows=json.loads((D/'wire71.json').read_bytes())['records']
    ix={r['sha']:i for i,r in enumerate(rows)}
    items=[None]*300
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if '/test/' in n and n.endswith('.jpg'):
                raw=z.read(n);items[ix[hashlib.sha256(raw).hexdigest()]]=analyze(raw)
    net=load_model(weights)
    base=Path(folder)
    a=np.array([q[0] for q in items])
    np.save(base/'geom81.npy',a)
    ys=np.array([r['y'] for r in rows])
    pred=np.zeros((300,3))
    for t,v in folds(rows):
        pred[v]=ExtraTreesClassifier(n_estimators=320,random_state=71,n_jobs=3,class_weight='balanced').fit(a[t],ys[t]).predict_proba(a[v])
    print('geometry',confusion_matrix(ys,pred.argmax(1)).tolist(),flush=True)
    for i,size in enumerate([(160,480),(160,160),(192,192)],1):
        p=base/('crop81-%d.npy'%i)
        if not p.exists():
            x=np.vstack([extract(net,[q[i] for q in items[j:j+12]],size) for j in range(0,300,12)])
            np.save(p,x)
        assess(np.load(p),rows)
    x=np.hstack([np.load(base/f'crop81-{i}.npy') for i in [1,2,3]]+[np.load(base/'view81-1.npy')])
    sc=assess(x,rows)
    out=[dict(sha=r['sha'],fold=r['fold'],y=r['y'],guess=int(t.argmax()),scores=t.round(6).tolist(),spot=q[4]) for r,t,q in zip(rows,sc,items)]
    (D/'strand81.json').write_text(json.dumps(out,separators=(',',':')),'utf8')
if __name__=='__main__':run(*sys.argv[1:])
