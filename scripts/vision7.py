"""Re-fit from scratch. Requires CR7-DET zip and NEU-CLS directory. No file from the v6 holdout."""
import hashlib,json,zipfile,sys,io,re,base64,subprocess,random
from pathlib import Path
import numpy as np
from PIL import Image
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import confusion_matrix
DOC=Path(__file__).resolve().parents[1]/'docs'
def run(zpath,neu,features_only=False):
    z=zipfile.ZipFile(zpath)
    prior={r['sha'] for r in json.loads((DOC/'steel6.json').read_bytes())['cases']}
    data={}
    for n in sorted(z.namelist()):
        if '/label/' not in n or not n.endswith('.txt'):continue
        labels={int(t.split()[0]) for t in z.read(n).decode().splitlines() if t.strip()}
        if len(labels)!=1:continue
        src=n.replace('/label/','/image/').replace('.txt','.jpg')
        sha=hashlib.sha256(z.read(src)).hexdigest()
        if sha in prior:continue
        num=int(re.findall(r'\d+',Path(src).stem)[-1])
        data[sha]=(src,labels.pop(),num)
    # reserve adjacent number blocks (100 file indices, with a 10-file exclusion zone)
    test=[s for s,(_,y,k) in data.items() if 201<=k<=300]
    fit=[s for s,(_,y,k) in data.items() if k<=190 or k>310]
    outside=random.Random(1024).sample(sorted(Path(neu).glob('*.bmp')),150)
    print('sets',len(fit),len(test),len(outside),flush=True)
    ids=fit+test
    js="""const {steelFeatures}=require('./steel6.js'),{detail7}=require('./texture7.js');require('readline').createInterface({input:process.stdin}).on('line',s=>{let a=Buffer.from(s,'base64');console.log(JSON.stringify(steelFeatures(a).concat(detail7(a))))})"""
    cache=Path('texture7-'+hashlib.sha256((''.join(ids)+js+str([p.name for p in outside])).encode()+(DOC/'texture7.js').read_bytes()).hexdigest()[:12]+'.npy')
    if not cache.exists():
        from concurrent.futures import ThreadPoolExecutor
        def make(indices):
            proc=subprocess.Popen(['node','-e',js],cwd=DOC,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            out=[]
            for i in indices:
                im=Image.open(io.BytesIO(z.read(data[ids[i]][0]))) if i<len(ids) else Image.open(outside[i-len(ids)]).resize((400,400))
                proc.stdin.write(base64.b64encode(im.convert('RGBA').tobytes()).decode()+'\n');proc.stdin.flush()
                out.append((i,json.loads(proc.stdout.readline())))
            proc.stdin.close();assert proc.wait()==0
            return out
        with ThreadPoolExecutor(4) as pool:
            X=np.array([r[1] for r in sorted(sum(pool.map(make,[range(j,len(ids)+len(outside),4) for j in range(4)]),[]))])
        np.save(cache,X)
    X=np.load(cache)
    n=len(fit);t=len(test);Y=np.array([data[s][1] for s in ids])
    if features_only:return X,Y,n,test
    mean=X[:n].mean(0);sd=X[:n].std(0);sd[sd<1e-6]=1
    Z=(X-mean)/sd
    for length in [X.shape[1]-64,X.shape[1]]:
        model=ExtraTreesClassifier(n_estimators=96,max_depth=12,min_samples_leaf=2,class_weight='balanced',random_state=72419,n_jobs=3)
        model.fit(Z[:n,:length],Y[:n])
        P=model.predict_proba(Z[n:,:length]);guess=np.argmax(P,axis=1)
        cm=confusion_matrix(Y[n:],guess[:t])
        print('correct',length,cm.trace(),cm.diagonal(),cm.sum(1),flush=True)
        if length<X.shape[1]:base=cm.tolist()
    trees=[]
    for tree in model.estimators_:
        q=tree.tree_
        trees.append([[int(k),round(float(q.threshold[j]),8),int(q.children_left[j]),int(q.children_right[j])] if k>=0 else (q.value[j,0]/q.value[j,0].sum()).round(7).tolist() for j,k in enumerate(q.feature)])
    reject=(np.abs(Z[n:])>4).sum(1)>=18
    reject|=P.max(1)<.45
    close=np.diff(np.sort(P,axis=1)[:,-2:],axis=1).ravel()<.12
    cases=[dict(sha=s,y=int(Y[n+i]),guess=int(guess[i]),reject=bool(reject[i]),close=bool(close[i])) for i,s in enumerate(test)]
    check=dict(train=n,baseline=base,cm=cm.tolist(),cases=cases,ood=len(outside),oodRejected=int(reject[t:].sum()),rejected=int(reject[:t].sum()),close=int(close[:t].sum()),priorExcluded=len(prior))
    print({k:v for k,v in check.items() if type(v)==int})
    for name,obj in [('texture7.json',dict(net=trees,mean=mean.tolist(),scale=sd.tolist())),('vision7.json',check)]:
        (DOC/name).write_text(json.dumps(obj,separators=(',',':')),'utf8')
if __name__=='__main__':run(*sys.argv[1:])
