"""Reproduce morphology ablation and negative transfer check on separate PatchCore images."""
from pathlib import Path
import numpy as np,json,sys,zipfile,hashlib,io,subprocess,base64
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import confusion_matrix
from PIL import Image
path=Path(__file__).resolve().parents[1]/'docs'
old=json.loads((path/'wire6.json').read_bytes())
z=zipfile.ZipFile(sys.argv[1])
names={hashlib.sha256(z.read(n)).hexdigest():n for n in z.namelist() if n.endswith('.jpg') and '/VLM/' not in n}
items=old['cases']+[dict(sha=k,y=0) for k,n in names.items() if 'PatchCore/' in n]
assert len(items)==500 and len({t['sha'] for t in items})==500
node="""const rl=require('readline').createInterface({input:process.stdin}),{shapeFeatures}=require('./shape6.js');rl.on('line',s=>{const [w,h,p]=JSON.parse(s);console.log(JSON.stringify(shapeFeatures(Buffer.from(p,'base64'),w,h)))})"""
proc=subprocess.Popen(['node','-e',node],cwd=path,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
data=[]
for t in items:
    p=Image.open(io.BytesIO(z.read(names[t['sha']]))).convert('RGBA')
    proc.stdin.write(json.dumps([p.width,p.height,base64.b64encode(p.tobytes()).decode()])+'\n');proc.stdin.flush()
    data.append(json.loads(proc.stdout.readline()))
proc.stdin.close();assert proc.wait()==0
train=np.array([x.get('guess',-1) is None for x in items]);y=np.array([x['y'] for x in items]);X=np.array(data)
model=ExtraTreesClassifier(n_estimators=80,max_depth=7,min_samples_leaf=2,random_state=3806,class_weight='balanced')
model.fit(X[train],y[train])
pred=model.predict(X)
trees=[]
for est in model.estimators_:
    t=est.tree_;a=[]
    for j,k in enumerate(t.feature):
        if k<0:a.append((t.value[j,0]/t.value[j,0].sum()).round(8).tolist())
        else:a.append([int(k),float(t.threshold[j]),int(t.children_left[j]),int(t.children_right[j])])
    trees.append(a)
test=(~train)&(np.arange(len(items))<300)
cm=confusion_matrix(y[test],pred[test]);false=sum(pred[300:]!=0)
print('shape',cm,cm.trace(),'control alerts',false)
out=dict(trees=trees,cm=cm.tolist(),negativeAlerts=int(false),cases=[dict(sha=t['sha'],y=t['y'],guess=int(pred[i]) if not train[i] else None) for i,t in enumerate(items)],samples=[dict(id=t['id'],features=data[t['id']]) for t in old['samples']])
(path/'shape6.json').write_bytes(json.dumps(out,separators=(',',':')).encode())
