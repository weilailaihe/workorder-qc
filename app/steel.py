"""Steel Plates Faults (UCI, CC BY 4.0). No coordinate/label columns as features."""
from pathlib import Path
from zipfile import ZipFile
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix,precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold
import numpy as np
import json,csv,io
root=Path(__file__).parent
def dataset():
    with ZipFile(root/'steel.zip') as z:
        names=z.read('Faults27x7_var').decode().split()
        a=np.loadtxt(z.open('Faults.NNA'))
    assert a.shape==(1941,34) and np.all(a[:,27:].sum(axis=1)==1)
    return names[4:27],a[:,4:27],a[:,28:30].sum(axis=1).astype(int)
fields,X,y=dataset()
def fit(idx):
    return RandomForestClassifier(n_estimators=180,min_samples_leaf=2,random_state=42,n_jobs=2).fit(X[idx],y[idx])
def metrics(truth,scores):
    pred=scores>=.5
    tn,fp,fn,tp=confusion_matrix(truth,pred,labels=[0,1]).ravel()
    precision,recall,f1,_=precision_recall_fscore_support(truth,pred,average='binary',zero_division=0)
    return dict(n=len(pred),tp=int(tp),fp=int(fp),fn=int(fn),tn=int(tn),precision=round(precision,4),recall=round(recall,4),f1=round(f1,4))
def evaluate():
    assert len(np.unique(X,axis=0))==len(X)
    cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=42)
    scores=np.zeros(len(y));fold=np.zeros(len(y),int)
    result={}
    for i,(train,test) in enumerate(cv.split(X,y),1):
        scores[test]=fit(train).predict_proba(X[test])[:,1]
        fold[test]=i
        result['fold'+str(i)]=metrics(y[test],scores[test])
    result['pooled']=metrics(y,scores)
    for col,src,dst in [(7,'300','400'),(8,'400','300')]:
        train=X[:,col]==1
        result[src+'to'+dst]=metrics(y[~train],fit(train).predict_proba(X[~train])[:,1])
    result['rows']=[[i+1,int(fold[i]),int(y[i]),round(float(scores[i]),8)] for i in range(len(y))]
    (root/'steel-results.json').write_text(json.dumps(result,separators=(',',':')),encoding='utf8')
    print({k:v for k,v in result.items() if k!='rows'})
    ids=np.argsort(-scores)[:8]
    with (root/'steel-example.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f);out.writerow(fields)
        out.writerows(X[ids])
def predict(raw):
    data=csv.reader(io.StringIO(raw),strict=True)
    if next(data,None)!=fields:raise ValueError('表头不一致')
    rows=[row for row in data if row]
    if not 1<=len(rows)<=500 or any(len(r)!=len(fields) for r in rows):raise ValueError('行列数不符')
    x=np.asarray(rows,dtype=float)
    if not np.isfinite(x).all():raise ValueError('存在缺失值')
    outside=((x<X.min(axis=0))|(x>X.max(axis=0))).any(axis=1)|(x[:,7]+x[:,8]!=1)|~np.isin(x[:,7:9],[0,1]).all(axis=1)
    lookup={v.tobytes():i for i,v in enumerate(X)}
    ref=json.loads((root/'steel-results.json').read_text())['rows']
    predictions=[]
    for i,v in enumerate(x,1):
        idx=lookup.get(v.tobytes())
        score=None if outside[i-1] else ref[idx][3] if idx is not None else None
        predictions.append(dict(row=i,source=idx+1 if idx is not None else None,score=score))
    return predictions
def build():
    tpl=(root/'routing.tpl').read_text(encoding='utf-8-sig')
    (root/'routing.html').write_text(tpl.replace('STEEL_DATA',(root/'steel-results.json').read_text(encoding='utf8')),encoding='utf8')
if __name__=='__main__':
    evaluate()
    build()

