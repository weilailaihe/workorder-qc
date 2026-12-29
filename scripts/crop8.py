"""Review panel from local wire geometry, no class label or filename in the panel."""
import cv2,numpy as np
def crop(data):
    a=cv2.imdecode(np.frombuffer(data,np.uint8),1)
    b,g,r=cv2.split(a.astype('float32'))
    mask=(r-b>10)&(r-g>9)&(r>50)
    coat=((r-g>94)&(r-b>80))|((g-b>75)&(r-b>95))
    y=np.flatnonzero(np.convolve((coat.sum(1)>12).astype(float),np.ones(14),'same')>9)
    end=(y[0] if y.size else len(mask))-8
    mass=mask[:end].sum(1)
    first=np.flatnonzero(mass>5)[0]
    active=mask[first:end]
    peaks=[]
    for values in (active.sum(1),active.argmax(1),active[:,::-1].argmax(1)):
        f=cv2.medianBlur(values[:,None].astype('float32'),5).ravel()
        dif=np.abs(f[6:]-f[:-6])
        peaks.append(dif)
    score=np.max(peaks,axis=0)
    score[:45]=0;score[-10:]=0
    center=first+int(np.argmax(score))+3
    def region(row):
        l=max(0,row-90);k=min(len(a),row+90)
        patch=a[l:k];w=a.shape[1]
        panel=np.full((400,400,3),229,dtype=np.uint8)
        scale=min(400/w,400/(k-l))
        area=cv2.resize(patch,(int(w*scale),int((k-l)*scale)),interpolation=cv2.INTER_CUBIC)
        hh,ww=area.shape[:2]
        panel[(400-hh)//2:(400-hh)//2+hh,(400-ww)//2:(400-ww)//2+ww]=area
        return panel
    upper=cv2.rotate(a,cv2.ROTATE_90_COUNTERCLOCKWISE)
    scene=cv2.resize(upper,(800,int(800*a.shape[1]/a.shape[0])))
    out=np.vstack((scene,np.hstack((region(first+60),region(center)))))
    return cv2.imencode('.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,94])[1].tobytes()
def sample(old):return sorted(old,key=lambda r:(abs(r['risk']-.5),r['sha']))[:48]
PROMPT='同一铜束的三种视角。上方全图逆时针旋转，端头在左。下方左图为端头，右图为主干轮廓变化位置，两图均为放大原方向。若有单根明显伸出整齐端面、散开或拉长为2，若股线在主干中戛然而止或留下短茬为1，平齐无断茬为0。只返回JSON对象 {"label":整数,"evidence":"二十字以内的形态依据"}，不判断是否放行。'
