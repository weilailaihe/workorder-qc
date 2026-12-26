"""Compute a secondary inspection threshold using only the original validation partition."""
from factory import load,fit,decode,features,root
import zipfile,numpy as np,json,cv2
if __name__=='__main__':
    cv2.setNumThreads(1)
    names,y,s=load()
    with zipfile.ZipFile(root/'CR7-DET.zip') as z:
        X=np.array([features(decode(z.read(k))) for k in names[s==1]])
    sc=fit().predict_proba(X)[:,1]
    keep=y[s==1]==1
    gate=max(t/100 for t in range(75) if (sc[keep]>=t/100).mean()>=.98)
    out=dict(gate=gate,tp=int((sc[keep]>=gate).sum()),fp=int((sc[~keep]>=gate).sum()),count=int(keep.sum()))
    print(out)
    (root/'gate.json').write_text(json.dumps(out))

