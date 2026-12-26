"""Compare two-source transfer with on-site training. Reuse the original splits, retrospective."""
from factory import load,decode,root,cv2,np,json,zipfile,cosine_similarity,threadpool_limits
from external import normalize,stats
from crossline import prep,model
from pathlib import Path
import hashlib,math
def inputs():
    names,y,part=load()
    with zipfile.ZipFile(root/'CR7-DET.zip') as z:
        for n,v,p in zip(names,y,part):yield 'CR7',Path(n).name,int(v),int(p),decode(z.read(n))
    for x in json.loads((root/'external.json').read_text())['rows']:
        if x['split']!='excluded':yield 'NEU',x['file'],x['y'],['fit','cal','test'].index(x['split']),decode((root/'NEU-CLS'/x['file']).read_bytes())
    with zipfile.ZipFile(root/'xsdd-original.zip') as z:
        fs={Path(k).name:k for k in z.namelist() if '/X-SDD/datas/' in k}
        for x in json.loads((root/'crossline.json').read_text())['rows']:
            if x['split']!='excluded':yield 'X-SDD',x['file'],x['y'],['fit','cal','test'].index(x['split']),decode(z.read(fs[x['file']]))
def calculate():
    cv2.setNumThreads(1)
    data=list(inputs());source,names,y,part=map(np.array,zip(*(x[:4] for x in data)))
    thumb=np.stack([normalize(g) for *_,g in data]);keep=np.ones(len(y),bool)
    with threadpool_limits(limits=2):
        for s in np.unique(source):
            i=source==s
            keep[i]=cosine_similarity(thumb[i],thumb[~i]).max(1)<.98
    print('near',sum(~keep),flush=True)
    v=[]
    for j,x in enumerate(data):
        v.append(prep(x[-1]))
        if j%1200==0:print(j,flush=True)
    v=np.stack(v)
    np.savez_compressed(root/'local-visual-cache.npz',X=v,y=y,part=part,source=source,names=names,keep=keep)
def run():
    a=np.load(root/'local-visual-cache.npz')
    X,y,p,s,n,k=(a[key] for key in ('X','y','part','source','names','keep'))
    result={}
    for target in np.unique(s):
        te=k&(s==target)&(p==2)
        out=dict(n=int(te.sum()),positives=int(sum(y[te])),exclude=int(sum(~k&(s==target))),rows=[dict(file=f,y=int(v)) for f,v in zip(n[te],y[te])])
        for mode,selection in [('other',s!=target),('site',s==target),('mix',s==s)]:
            tr=k&selection&(p==0);ca=k&selection&(p==1)
            clf=model(X[tr],y[tr]);scores=clf.predict_proba(X)[:,1]
            # Freeze the source-only threshold before evaluating on the target.
            t=max(i/100 for i in range(101) if np.mean(scores[ca&(y==1)]>=i/100)>=.95)
            r=stats(y[te],scores[te],t)
            top=np.argsort(-scores[te],kind='stable')[:math.ceil(.2*te.sum())]
            out[mode]=r|dict(queue=len(top),found=int(sum(y[te][top])),train=int(tr.sum()),cal=int(ca.sum()))
            for rec,val in zip(out['rows'],scores[te]):rec[mode]=float(val)
        result[target]=out;print(target,{a:(out[a]['found'],out[a]['tp'],out[a]['fp']) for a in ('other','site','mix')},flush=True)
    (root/'visual-transfer.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':
    if not (root/'local-visual-cache.npz').exists():calculate()
    run()

