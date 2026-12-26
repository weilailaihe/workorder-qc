"""Exploratory follow-up after reviewing test errors. Never claim blind replication."""
from paired import root,load,photos,score
import json,cv2,zipfile,numpy as np
def streak(g):
    # Specific to the fixed GX433724 framing. Compare a thin horizontal bright
    # structure with the two neighboring strips. Exclude both the punched hole
    # and the global highlights outside the stiffening rib.
    if g.shape!=(250,700):raise ValueError('GX433724')
    src=g.astype('float32')
    white=max(30,float(np.percentile(src,99.9)))
    ridge=np.maximum(0,src-np.maximum(np.roll(src,6,axis=0),np.roll(src,-6,axis=0)))
    signal=cv2.boxFilter(ridge,-1,(23,3))/white
    roi=signal[105:140,375:630]
    y,x=np.unravel_index(roi.argmax(),roi.shape)
    return float(roi[y,x]),int(x+375),int(y+105)
def choose(y,v):
    return float(max(t/1000 for t in range(1001) if np.mean(v[y==1]>=t/1000)>=.95))
def run():
    rows=load()
    with zipfile.ZipFile(root/'pairs.zip') as z:
        for x in rows:
            a,b=photos(x['id'],z)
            x['light'],x['cx'],x['cy']=streak(b)
    v=np.array([x['light'] for x in rows]);y=np.array([x['y'] for x in rows])
    cal=np.array([x['split']=='cal' for x in rows]);test=np.array([x['split']=='test' for x in rows])
    t=choose(y[cal],v[cal])
    print('light',t,score(y[cal],v[cal],t),score(y[test],v[test],t))
    d=json.loads((root/'pairs.json').read_text())
    d['results']['light']=dict(t=t,cal=score(y[cal],v[cal],t),test=score(y[test],v[test],t))
    ids={x['id']:x for x in rows}
    for x in d['rows']:x.update({k:ids[x['id']][k] for k in ['light','cx','cy']})
    # Guardrail calibrated on normal samples only. Require at least one extra gray level.
    def ceiling(ref):return round(float(np.max(v[ref & (y==0)]))+1/255,6)
    limit=ceiling(~test)
    d['results']['local']=dict(t=limit,test=score(y[test],v[test],limit))
    print('local',d['results']['local'])
    d['stress']={}
    with zipfile.ZipFile(root/'pairs.zip') as z:
        for name,op in [('dim',lambda g:np.rint(g*.5).astype('uint8')),('blur',lambda g:cv2.GaussianBlur(g,(11,11),3)),('shift',lambda g:cv2.warpAffine(g,np.float32([[1,0,0],[0,1,30]]),(700,250))),('flipped',lambda g:cv2.flip(g,1))]:
            vals=np.array([streak(op(photos(x['id'],z)[1]))[0] for x in d['rows']])
            d['stress'][name]=score(y[test],vals,limit)
            for r,k in zip(d['rows'],vals):r[name]=round(float(k),8)
    print('stress',d['stress'])
    # Cross-check every group once with a threshold chosen from the other four chronological blocks.
    blocks=np.zeros(len(y),int)
    for kind in [0,1]:
        for i,ix in enumerate(np.array_split(np.where(y==kind)[0],5)):blocks[ix]=i
    d['blocks']=[]
    for i in range(5):
        keep=blocks!=i;cut=ceiling(keep)
        out=dict(t=cut,**score(y[~keep],v[~keep],cut))
        print(i,out)
        d['blocks'].append(out)
    (root/'inspection.json').write_text(json.dumps(d))
if __name__=='__main__':run()

