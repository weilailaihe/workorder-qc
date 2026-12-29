"""New probe, separate from training or threshold setting. Simulated optics and pen strokes."""
import random,sys,hashlib,json,time
from pathlib import Path
import numpy as np
import cv2
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
from photo9 import parse_photo

def build(i):
    rng=random.Random(940219+i)
    names=['MIN','MAX','ACT']
    rng.shuffle(names)
    f=rng.choice([0,2,4])
    img=np.full((620,1100,3),248,np.uint8)
    raw=[]
    for j in range(4):
        lo=rng.randint(11000,89000)
        hi=lo+rng.randint(19,75)
        raw.append([lo,hi,[lo-1,hi+1,lo,lo+7][(j+i)%4]])
    fmt=lambda v:f'{v//1000}.{v%1000:03d}'
    expected=[[fmt(t) for t in row] for row in raw]
    for x in range(70,1031,320):cv2.line(img,(x,60),(x,560),(30,)*3,4)
    for y in range(60,561,100):cv2.line(img,(70,y),(1030,y),(30,)*3,4)
    for j,key in enumerate(names):
        k=['MIN','MAX','ACT'].index(key)
        for l,s in enumerate([key]+[r[k] for r in expected]):
            size=1.45 if f!=4 else 1.25
            w=cv2.getTextSize(s,f,size,2)[0][0]
            cv2.putText(img,s,(230+j*320-w//2,125+l*100),f,size,(12,)*3,2,cv2.LINE_AA)
    cv2.putText(img,'QC   /   '+str(9001+i)+'   mm',(70,40),0,.88,(50,)*3,2)
    kind=i%5
    if kind==0:
        src=np.float32([[0,0],[1099,0],[0,619],[1099,619]])
        dst=np.float32([[rng.randrange(95),5],[1040,45],[12,565],[1079,595]])
        img=cv2.warpPerspective(img,cv2.getPerspectiveTransform(src,dst),(1100,620),borderValue=(187,)*3)
    if kind==1:
        mask=np.arange(1100)[None,:]+np.arange(620)[:,None]*.7
        img=(img*np.clip((mask-rng.randrange(220,620))/130,.48,1)[:,:,None]).astype('uint8')
    if kind==2:img=cv2.GaussianBlur(img,(17,17),rng.uniform(1.6,3.6))
    if kind==3:
        X,Y=230+names.index('ACT')*320,205+rng.randrange(4)*100
        cv2.polylines(img,[np.int32([[X-96,Y+5],[X+80,Y-6],[X-64,Y-6],[X+76,Y+8]])],False,(15,20,190),3)
        cv2.putText(img,str(rng.randrange(10)),(X+85,Y+30),cv2.FONT_HERSHEY_SCRIPT_SIMPLEX,1.8,(15,20,190),3)
    if kind==4:
        img=cv2.resize(img,(rng.randrange(450,730),350),interpolation=cv2.INTER_AREA)
    b=cv2.imencode('.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,72])[1].tobytes()
    return b,expected,kind

def main():
    out=[]
    for i in range(50):
        b,gold,k=build(i)
        start=time.perf_counter()
        a=parse_photo(b)
        status=('hold' if a['pending'] else 'correct' if a['rows']==gold and k!=3 else 'unsafe')
        out.append(dict(id=i+9001,kind=k,status=status,reason=a['reason'],sha256=hashlib.sha256(b).hexdigest(),expected=gold,read=a['rows']))
        print(i,status,a['reason'],round(time.perf_counter()-start,2),flush=True)
        if i<5:(root/f'docs/sample9-{k}.jpg').write_bytes(b)
    (root/'docs/photos9.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf8')
if __name__=='__main__':main()
