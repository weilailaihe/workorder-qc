"""Feature transfer from a frozen torchvision backbone. Preserve all five buffered folds."""
import hashlib,json,zipfile,sys
from pathlib import Path
import numpy as np,cv2
from sklearn.svm import SVC
from sklearn.metrics import confusion_matrix
D=Path(__file__).resolve().parents[1]/'docs'
def load_model(weights):
    import torch
    from torchvision.models import resnet18
    torch.set_num_threads(5)
    assert hashlib.sha256(Path(weights).read_bytes()).hexdigest().startswith('f37072fd')
    net=resnet18(weights=None)
    net.load_state_dict(torch.load(weights,map_location='cpu',weights_only=True))
    return net.eval()
def roi(raw):
    a=cv2.imdecode(np.frombuffer(raw,np.uint8),1)
    if a is None or a.shape[0]!=1079 or not 60<=a.shape[1]<=600:raise ValueError('需要数据集同方向的 1079 像素高原图块')
    b,g,r=cv2.split(a.astype('float32'))
    metal=(r-g>10)&(r-b>9)&(r>54)
    coat=((r-g>96)&(r-b>83))|((g-b>79)&(r-b>92))
    y=np.flatnonzero(np.convolve((coat.sum(1)>13).astype(float),np.ones(15),'same')>10)
    end=y[0] if len(y) else len(a)
    v=np.flatnonzero(metal[:end].sum(1)>6)
    if len(v)<90:raise ValueError('金属段过短或不清晰')
    start=max(0,v[0]-20);end=min(end,v[-1]+1)
    return a[start:end,:,::-1].copy()
def extract(net,batch,size):
    import torch
    with torch.inference_mode():
        x=np.stack([cv2.resize(im,size,interpolation=cv2.INTER_AREA) for im in batch])
        x=torch.from_numpy(x).float().permute(0,3,1,2)/255.
        x=(x-torch.tensor([.485,.456,.406])[None,:,None,None])/torch.tensor([.229,.224,.225])[None,:,None,None]
        x=net.layer1(net.maxpool(net.relu(net.bn1(net.conv1(x)))))
        out=[]
        for layer in (net.layer2,net.layer3,net.layer4):
            x=layer(x)
            out.extend([x.mean((2,3)),x.amax((2,3)),x[:,:,:max(1,x.size(2)//4)].amax((2,3)),x[:,:,max(1,x.size(2)//5):].amax((2,3))])
        return torch.cat(out,dim=1).numpy()
def folds(rows):
    for k in range(5):
        v=[i for i,r in enumerate(rows) if r['fold']==k]
        t=[i for i,r in enumerate(rows) if all(r['y']!=rows[j]['y'] or abs(r['rank']-rows[j]['rank'])>2 for j in v)]
        yield t,v
def project(x,idx):
    m=x[idx].mean(0);sd=x[idx].std(0)
    a=np.clip((x-m)/np.maximum(.1,sd),-5,5)
    return a/np.maximum(np.linalg.norm(a,axis=1)[:,None],.0001)
def assess(x,rows):
    y=np.array([r['y'] for r in rows]);scores=np.zeros((len(y),3))
    for t,v in folds(rows):
        z=project(x,t)
        clf=SVC(kernel='linear',C=5,class_weight='balanced')
        scores[v]=clf.fit(z[t],y[t]).decision_function(z[v])
    print(confusion_matrix(y,scores.argmax(1)).tolist(),flush=True)
    return scores
def run(source,weights,folder):
    rows=json.loads((D/'wire71.json').read_bytes())['records']
    idx={r['sha']:i for i,r in enumerate(rows)}
    items=[None]*len(rows)
    with zipfile.ZipFile(source) as archive:
        for name in archive.namelist():
            if '/test/' in name and name.endswith('.jpg'):
                raw=archive.read(name)
                items[idx[hashlib.sha256(raw).hexdigest()]]=roi(raw)
    net=load_model(weights)
    views=[]
    for i,size in enumerate([(160,416),(224,672)]):
        path=Path(folder)/('view81-%d.npy'%i)
        if not path.exists():
            data=[]
            for j in range(0,300,12):
                data.append(extract(net,items[j:j+12],size))
                if j%60==0:print(size,j,flush=True)
            np.save(path,np.vstack(data))
        x=np.load(path);views.append(x);assess(x,rows)
    x=np.hstack(views);sc=assess(x,rows)
    out=[dict(sha=r['sha'],fold=r['fold'],y=r['y'],guess=int(t.argmax()),scores=t.round(6).tolist()) for r,t in zip(rows,sc)]
    (D/'wire81.json').write_text(json.dumps(out,separators=(',',':')),'utf8')
if __name__=='__main__':run(*sys.argv[1:])
