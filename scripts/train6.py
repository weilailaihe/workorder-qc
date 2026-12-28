"""Disjoint CR7-DET training and evaluation by image digest, not by mill or coil."""
from pathlib import Path
import io,hashlib,json,sys,base64,zipfile,subprocess
from PIL import Image
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import confusion_matrix
d=Path(__file__).resolve().parents[1]/'docs';z=zipfile.ZipFile(sys.argv[1]);records={}
for n in sorted(z.namelist()):
    if not n.endswith('.txt') or '/label/' not in n:continue
    labels={int(a.split()[0]) for a in z.read(n).decode().splitlines() if a.strip()}
    if len(labels)!=1:continue
    src=n.replace('/label/','/image/').replace('.txt','.jpg');digest=hashlib.sha256(z.read(src)).hexdigest()
    records[digest]=(src,labels.pop())
hold=[s for row in json.loads(Path(sys.argv[2]).read_bytes()) if row['kind']=='strip' for s,y in row['items']]
assert len(set(hold))==210
xs=sorted(set(records)-set(hold))+hold
print(len(xs),flush=True)
node="""const rl=require('readline').createInterface({input:process.stdin}),{steelFeatures}=require('./steel6.js');rl.on('line',s=>{console.log(JSON.stringify(steelFeatures(Buffer.from(s,'base64'))))})"""
proc=subprocess.Popen(['node','-e',node],cwd=d,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def feats(s):
    p=Image.open(io.BytesIO(z.read(records[s][0]))).convert('RGBA')
    proc.stdin.write(base64.b64encode(p.tobytes()).decode()+'\n');proc.stdin.flush()
    return json.loads(proc.stdout.readline())
cache=Path('train-features.npy')
if not cache.is_file():
    X=np.array([feats(s) for s in xs]);np.save(cache,X)
else:X=np.load(cache)
proc.stdin.close();assert proc.wait()==0
y=np.array([records[s][1] for s in xs]);mean=X[:-210].mean(0);sd=X[:-210].std(0);sd[sd<1e-6]=1
Z=(X-mean)/sd
model=ExtraTreesClassifier(n_estimators=64,max_depth=10,min_samples_leaf=3,n_jobs=3,random_state=713)
model.fit(Z[:-210],y[:-210]);pred=model.predict(Z[-210:]);prob=model.predict_proba(Z[-210:])
trees=[]
for est in model.estimators_:
    t=est.tree_;a=[]
    for j,k in enumerate(t.feature):
        if k<0:a.append((t.value[j,0]/t.value[j,0].sum()).round(7).tolist())
        else:a.append([int(k),round(float(t.threshold[j]),8),int(t.children_left[j]),int(t.children_right[j])])
    trees.append(a)
cm=confusion_matrix(y[-210:],pred)
print('steel',cm,cm.trace(),flush=True)
samples=[]
for i in range(7):
    j=next(j for j,s in enumerate(hold) if records[s][1]==i)
    (d/f'steel6-{i}.jpg').write_bytes(z.read(records[hold[j]][0]))
    samples.append(dict(id=j,features=X[-210+j].tolist()))
out=dict(net=trees,mean=mean.tolist(),scale=sd.tolist(),train=len(xs)-210,training_sha=hashlib.sha256(''.join(xs[:-210]).encode()).hexdigest(),cm=cm.tolist(),cases=[dict(sha=s,y=records[s][1],guess=int(pred[j]),scores=prob[j].round(6).tolist()) for j,s in enumerate(hold)],samples=samples)
(d/'steel6.json').write_bytes(json.dumps(out,separators=(',',':')).encode())
