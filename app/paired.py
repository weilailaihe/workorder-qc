"""Pasanisi & Consorzio Intellimech (2026), Zenodo 18731788, CC BY 4.0.
Prepare one sample per same-second camera pair. Time and class are never inputs.
"""
from pathlib import Path
import zipfile,cv2,numpy as np,json,io,sys,hashlib,collections,random
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import roc_auc_score
root=Path(__file__).parent
cams=['GX433723','GX433724']
def prepare():
    f=root/'sheet_metal_component.zip'
    with f.open('rb') as r:assert hashlib.file_digest(r,'md5').hexdigest()=='0919900c73b690f854a345a3dc650991'
    groups=collections.defaultdict(dict)
    with zipfile.ZipFile(f) as src,zipfile.ZipFile(root/'pairs.zip','w') as dest:
        for name in src.namelist():
            if not name.endswith('.png'):continue
            stamp,cam=name[:-4].split('_');groups[stamp][cam]=name
        sel=[k for k,v in sorted(groups.items()) if all(c in v for c in cams)]
        print('groups, pairs',len(groups),len(sel),flush=True)
        # Fixed, class-stratified chronological partition. Drop any previously seen exact photo.
        ids=list(range(1,len(sel)+1));random.Random(202612).shuffle(ids)
        seen=set();meta=[]
        for i,stamp in enumerate(sel):
            sid='P%03d'%ids[i];label=int(stamp.startswith('broken/'))
            files=[groups[stamp][c] for c in cams]
            b=[src.read(k) for k in files]
            imgs=[cv2.imdecode(np.frombuffer(x,np.uint8),0) for x in b]
            keys=[hashlib.sha256(x.tobytes()).hexdigest() for x in imgs]
            if any(k in seen for k in keys):continue
            seen.update(keys)
            for j,g in enumerate(imgs):
                assert g.shape==(1000,[1600,2800][j]),g.shape
                resized=cv2.resize(g,(g.shape[1]//4,250),interpolation=cv2.INTER_AREA)
                dest.writestr(sid+str(j)+'.png',cv2.imencode('.png',resized)[1].tobytes())
            meta.append(dict(id=sid,stamp=stamp.split('/')[1],y=label,hash=keys))
        for y in [0,1]:
            part=[x for x in meta if x['y']==y];n=len(part)
            for i,x in enumerate(part):x['split']='train' if i<int(n*.5) else 'cal' if i<int(n*.70) else 'test'
        dest.writestr('meta.json',json.dumps(meta))
        print(collections.Counter((x['y'],x['split']) for x in meta),flush=True)
def load():
    with zipfile.ZipFile(root/'pairs.zip') as z:return json.loads(z.read('meta.json'))
def photos(sid,z):
    return [cv2.imdecode(np.frombuffer(z.read(sid+str(j)+'.png'),np.uint8),0) for j in range(2)]
def feat(g):
    # Fixed spatial grids of brightness, edges and high-intensity pixels.
    grad=cv2.magnitude(cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1))
    return np.concatenate([cv2.resize(x.astype('float32'),(16,10),interpolation=cv2.INTER_AREA).ravel() for x in (g,grad,g>150)])
def control(g):
    return [g.mean(),g.std(),*(np.percentile(g,[50,95,99,99.9]))]
def score(y,s,t):
    pred=s>=t;tp=int(sum(pred & (y==1)));fp=int(sum(pred & (y==0)))
    return dict(tp=tp,fp=fp,fn=int(sum(y))-tp,tn=int(sum(y==0))-fp,auc=round(float(roc_auc_score(y,s)),4))
def train():
    meta=load()
    with zipfile.ZipFile(root/'pairs.zip') as z:
        f=[];c=[]
        for x in meta:
            a,b=photos(x['id'],z);f.append([feat(a),feat(b)]);c.append(control(a)+control(b))
    f=np.array(f)
    y=np.array([x['y'] for x in meta]);tr,ca,te=[np.array([x['split']==p for x in meta]) for p in ('train','cal','test')]
    results={}
    for name,X in [('exposure',np.array(c)),('left',f[:,0]),('right',f[:,1]),('both',f.reshape(len(f),-1))]:
        m=ExtraTreesClassifier(n_estimators=200,min_samples_leaf=2,class_weight='balanced',random_state=42,n_jobs=3).fit(X[tr],y[tr])
        s=m.predict_proba(X)[:,1]
        t=max(i/100 for i in range(101) if (s[ca & (y==1)]>=i/100).mean()>=.95)
        results[name]=dict(t=t,cal=score(y[ca],s[ca],t),test=score(y[te],s[te],t))
        print(name,results[name],flush=True)
        for r,v in zip(meta,s):r[name]=round(float(v),8)
    d=dict(results=results,rows=[{k:v for k,v in x.items() if k!='hash'} for x in meta if x['split']=='test'])
    (root/'pairs.json').write_text(json.dumps(d))
if __name__=='__main__':
    cv2.setNumThreads(1)
    if '--original' in sys.argv:prepare()
    train()

