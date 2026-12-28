"""Project-specific split, not an official score. Use Insulated_wire_dataset.zip."""
import sys,zipfile,subprocess,json,hashlib,io
from pathlib import Path
from PIL import Image
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import confusion_matrix
root=Path(__file__).resolve().parents[1];path=root/'docs'
z=zipfile.ZipFile(sys.argv[1]);files=[]
for k,name in enumerate(['good','cut_strands','pulled_strands']):
    a=sorted([n for n in z.namelist() if '/test/'+name+'/' in n and n.endswith('.jpg')],key=lambda n:n.split('_')[-1])
    for j,n in enumerate(a):files.append((n,k,j>=len(a)*2//3))
assert len(files)==300
node="""const rl=require('readline').createInterface({input:process.stdin}),{wireFeatures}=require('./wire6.js');rl.on('line',s=>{const [w,h,p]=JSON.parse(s); console.log(JSON.stringify(wireFeatures(Buffer.from(p,'base64'),w,h)))})"""
import base64
proc=subprocess.Popen(['node','-e',node],cwd=path,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
data=[];hashes=[]
for n,k,test in files:
    binary=z.read(n);hashes.append(hashlib.sha256(binary).hexdigest())
    p=Image.open(io.BytesIO(binary)).convert('RGBA')
    proc.stdin.write(json.dumps([p.width,p.height,base64.b64encode(p.tobytes()).decode()])+'\n');proc.stdin.flush()
    data.append(json.loads(proc.stdout.readline()))
proc.stdin.close();assert proc.wait()==0
X=np.array(data);y=np.array([k for _,k,t in files]);test=np.array([t for _,k,t in files])
assert not set(np.array(hashes)[test])&set(np.array(hashes)[~test])
scaler=StandardScaler().fit(X[~test]);model=LogisticRegression(C=.009,max_iter=2000,class_weight='balanced',random_state=61).fit(scaler.transform(X[~test]),y[~test])
w=model.coef_/scaler.scale_;b=model.intercept_-w@scaler.mean_
w=w.round(8);b=b.round(8)
pred=(X@w.T+b).argmax(axis=1)
results=[dict(sha=h,y=k,guess=int(pred[j]) if t else None) for j,(h,(_,k,t)) in enumerate(zip(hashes,files))]
cm=confusion_matrix(y[test],pred[test]);print('train/test',sum(~test),sum(test),cm,cm.trace())
samples=[]
for k in range(3):
    i=next(i for i,(_,v,t) in enumerate(files) if v==k and t)
    (path/f'wire{k}.jpg').write_bytes(z.read(files[i][0]))
    samples.append(dict(id=i,sha=hashes[i],features=data[i]))
out=dict(w=w.tolist(),b=b.tolist(),cm=cm.tolist(),cases=results,samples=samples)
(path/'wire6.json').write_bytes(json.dumps(out,separators=(',',':')).encode())
