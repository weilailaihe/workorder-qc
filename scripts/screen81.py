"""Two independent linear margins for protrusion and cuts, with fold-specific scaling."""
from strand81 import *
import argparse
def train(x,y):
    m=x.mean(0);s=np.maximum(.1,x.std(0))
    z=project(x,np.arange(len(x)))
    clf=SVC(kernel='linear',C=5,class_weight='balanced').fit(z,y)
    return dict(mean=m.tolist(),std=s.tolist(),coef=clf.coef_[0].tolist(),bias=float(clf.intercept_[0]))
def score(model,x):
    a=np.clip((x-np.asarray(model['mean']))/np.asarray(model['std']),-5,5)
    return (a@np.asarray(model['coef']))/np.maximum(.0001,np.linalg.norm(a,axis=-1))+model['bias']
def fit(a,b,y,t):
    neg=[j for j in t if y[j]!=2]
    return train(a[t],y[t]==2),train(b[neg],y[neg]==1)
def infer(model,a,b):
    pull,cut=score(model[0],a),score(model[1],b)
    return pull,cut,np.where(pull>0,2,np.where(cut>0,1,0))
def rebuild(folder):
    base=Path(folder)
    a=np.hstack([np.load(base/'geom81.npy'),np.load(base/'view81-1.npy')])
    b=np.hstack([np.load(base/f'crop81-{i}.npy') for i in (1,2,3)])
    rows=json.loads((D/'wire71.json').read_bytes())['records']
    spots=json.loads((D/'strand81.json').read_bytes())
    y=np.array([r['y'] for r in rows]);out=[None]*len(rows)
    for k,(t,v) in enumerate(folds(rows)):
        model=fit(a,b,y,t)
        p,q,z=infer(model,a[v],b[v])
        for j,idx in enumerate(v):
            out[idx]=dict(sha=rows[idx]['sha'],fold=k,y=int(y[idx]),pull=float(p[j]),cut=float(q[j]),guess=int(z[j]),spot=spots[idx]['spot'])
    print(confusion_matrix(y,[o['guess'] for o in out]).tolist())
    (D/'screen81.json').write_text(json.dumps(out,separators=(',',':')),'utf8')
    deployed=fit(a,b,y,list(range(len(y))))
    (D.parent/'scripts'/'linear81.json').write_text(json.dumps(deployed,separators=(',',':')),'utf8')
def predict(raw,weights):
    net=load_model(weights)
    m=json.loads((D.parent/'scripts'/'linear81.json').read_bytes())
    data=analyze(raw)
    a=np.hstack([np.array(data[0]),extract(net,[roi(raw)],(224,672))[0]])
    b=np.hstack([extract(net,[im],sz)[0] for im,sz in zip(data[1:4],[(160,480),(160,160),(192,192)])])
    p,q,z=infer(m,a,b)
    return dict(sha=hashlib.sha256(raw).hexdigest(),candidate=['未检出明确断股或散股','疑似断股','疑似散股'][int(z)],pullMargin=round(float(p),4),cutMargin=round(float(q),4),inspectPixel=data[4],manualReview=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--build',type=Path)
    parser.add_argument('--image',type=Path)
    parser.add_argument('--weights',type=Path)
    arg=parser.parse_args()
    if arg.build:rebuild(arg.build)
    elif arg.image and arg.weights:print(json.dumps(predict(arg.image.read_bytes(),arg.weights),ensure_ascii=False))
    else:parser.error('Use --build FEATURE_FOLDER or --image FILE --weights FILE')
