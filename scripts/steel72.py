"""Kernel vote on local texture. Select regularization on training blocks only."""
import numpy as np
from vision7 import run,DOC
import sys,json
from sklearn.metrics import confusion_matrix
from scipy.spatial.distance import cdist
from scipy.linalg import solve

def normalized(x,n):
    m=x[:n].mean(0);sd=x[:n].std(0);sd[sd<1e-6]=1
    z=np.clip((x-m)/sd,-5,5)
    return m,sd,z/np.maximum(np.linalg.norm(z,axis=1,keepdims=True),.001)
def fit(X,Y,n,test):
    targets=np.eye(7)[Y]
    idx=np.arange(n)
    train=idx[idx%10>=2];val=idx[idx%10<2]
    perm=np.r_[train,val]
    _,_,z=normalized(X[perm],len(train))
    d=cdist(z,z,'sqeuclidean')
    scores=[]
    for gamma in [.3,1.,2.]:
        k=np.exp(-gamma*d)
        a=len(train)
        for reg in [.01,.1]:
            w=solve(k[:a,:a]+reg*np.eye(a),targets[train],assume_a='pos')
            pred=(k[a:,:a]@w).argmax(1)
            scores.append((int((pred==Y[val]).sum()),gamma,reg))
    print('training validation',scores,flush=True)
    _,gamma,reg=max(scores)
    m,s,z=normalized(X,n)
    # Round before inference so the stored model is reproducible.
    ztrain=z[:n].round(5)
    k=np.exp(-gamma*cdist(ztrain,ztrain,'sqeuclidean'))
    w=solve(k+reg*np.eye(n),targets[:n],assume_a='pos').round(6)
    kernels=np.exp(-gamma*cdist(z[n:],ztrain,'sqeuclidean'))
    p=kernels@w
    prediction=p.argmax(1)
    margin=np.sort(p,axis=1)[:,-1]-np.sort(p,axis=1)[:,-2]
    reject=(margin<.20)|(kernels.max(1)<.55)
    cm=confusion_matrix(Y[n:],prediction[:len(test)])
    print(cm,cm.trace(),'reject',reject[:len(test)].sum(),'outside',reject[len(test):].sum())
    prior=json.loads((DOC/'vision7.json').read_bytes())['cases']
    assert [r['sha'] for r in prior]==test and [r['y'] for r in prior]==Y[n:].tolist()
    records=[dict(sha=h,y=int(Y[n+i]),guess=int(prediction[i]),reject=bool(reject[i]),margin=round(float(margin[i]),5)) for i,h in enumerate(test)]
    out=dict(cm=cm.tolist(),records=records,validation=scores,ood=int(reject[len(test):].sum()),gamma=gamma,reg=reg)
    if '--write' in sys.argv:
        (DOC/'steel72.json').write_text(json.dumps(out,separators=(',',':')),'utf8')
        (DOC/'kernel72.json').write_text(json.dumps(dict(mean=m.tolist(),sd=s.tolist(),gamma=gamma,basis=ztrain.tolist(),weight=w.tolist()),separators=(',',':')),'utf8')
if __name__=='__main__':fit(*run(sys.argv[1],sys.argv[2],True))
