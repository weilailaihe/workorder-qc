"""Optional local four-row OCR for boxed MIN/MAX/ACT sheets (mm). All output needs sign-off."""
import re, functools
from pathlib import Path
import cv2
import numpy as np

@functools.lru_cache(1)
def reader():
    import rapidocr_onnxruntime as rapid
    from rapidocr_onnxruntime.ch_ppocr_v3_rec.text_recognize import TextRecognizer
    weights=Path(rapid.__file__).parent/'models/ch_PP-OCRv3_rec_infer.onnx'
    return TextRecognizer(dict(model_path=str(weights),use_cuda=False,rec_img_shape=[3,48,320],rec_batch_num=15))

def parse_photo(b,*,inch=False):
    from team6 import inspect_rows
    img=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_COLOR)
    result={'pending':True,'reason':'未找到完整表框','rows':[]}
    if img is None:return result
    gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
    lines=cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,45,10)
    hulls,_=cv2.findContours(cv2.bitwise_and(lines, np.uint8(gray<146)*255),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    def outline(hulls):
        if hulls:
            h=max(hulls,key=cv2.contourArea)
            pts=cv2.approxPolyDP(h,.02*cv2.arcLength(h,True),True).reshape(-1,2)
            if len(pts)==4 and cv2.contourArea(h)>.30*gray.size:return pts
    pts=outline(hulls)
    if pts is None:
        def centres(axis,count):
            marks=np.where((gray<120).mean(axis)>.65)[0]
            groups=np.split(marks,np.where(np.diff(marks)>1)[0]+1)
            if len(groups)!=count:return
            c=[int(np.mean(z)) for z in groups]
            if min(np.diff(c))>0.9*max(np.diff(c)):return c
        xx,yy=centres(0,4),centres(1,6)
        if xx and yy:pts=np.array([[x,y] for y in (yy[0],yy[-1]) for x in (xx[0],xx[-1])])
    if pts is None:
        # Join broken frame edges, retaining the original pixels for OCR.
        for threshold in (166,199):
            binary=cv2.bitwise_and(lines,np.uint8(gray<threshold)*255)
            joined=cv2.morphologyEx(binary,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))
            pts=outline(cv2.findContours(joined,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0])
            if pts is not None:break
    if pts is None:return result
    pts=pts[pts[:,1].argsort()]
    quad=np.float32([*sorted(pts[:2],key=lambda x:x[0]),*sorted(pts[2:],key=lambda x:x[0])])
    grid=cv2.warpPerspective(img,cv2.getPerspectiveTransform(quad,np.float32([[0,0],[960,0],[0,500],[960,500]])),(960,500))
    g=cv2.cvtColor(grid,cv2.COLOR_BGR2GRAY)
    line=cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_MEAN_C,cv2.THRESH_BINARY_INV,41,12)>0
    if (any(line[i-6:i+7].mean(1).max()<.70 for i in range(100,500,100)) or
        any(line[:,i-6:i+7].mean(0).max()<.70 for i in [320,640])):
        return dict(result,reason='行列与模板不符')
    if np.count_nonzero(grid[:,:,2].astype(int)-grid[:,:,0]>60)>60:
        return dict(result,reason='有彩色批注，请核对原件')
    cells=[];raw=[]
    for y in range(5):
        for x in range(3):
            v=g[100*y+10:100*y+90,320*x+12:320*x+308]
            ink=cv2.adaptiveThreshold(v,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY_INV,23,10)
            if y:
                # Reject strokes across the digit group, including black ink edits.
                segments=cv2.HoughLinesP(ink,1,np.pi/360,55,minLineLength=84,maxLineGap=4)
                if segments is not None and any(abs(y1-y2)<35 and abs(x1-x2)>83 for x1,y1,x2,y2 in segments[:,0,:]):
                    return dict(result,reason='疑似划改，须查看原件')
            norm=cv2.divide(v,cv2.GaussianBlur(v,(31,31),10),scale=250)
            raw.append(cv2.cvtColor(cv2.resize(v[4:-4,10:-10],(278,76)),cv2.COLOR_GRAY2BGR))
            cells.append(cv2.cvtColor(norm,cv2.COLOR_GRAY2BGR))
    a,_=reader()(cells+raw)
    if any(j[0].strip()!=k[0].strip() for j,k in zip(a[:15],a[15:])):return dict(result,reason="两次识别读数不同")
    texts=[t.strip() for t,_ in a[:15]]
    names=texts[:3]
    if sorted(names)!=['ACT','MAX','MIN']:return dict(result,reason='表头待核')
    pattern=r'[0-9]{1,3}\.[0-9]{4}' if inch else r'[0-9]{1,3}\.[0-9]{3}'
    if not all(re.fullmatch(pattern,t) for t in texts[3:]):
        return dict(result,reason='空白或小数格式存疑')
    if min(float(p) for _,p in a)<.52:return dict(result,reason='字符置信度低')
    rows=[[texts[i+names.index(n)] for n in ('MIN','MAX','ACT')] for i in range(3,15,3)]
    if any(not 0<float(lo)<float(hi) or float(v)<=0 for lo,hi,v in rows):
        return dict(result,reason='读数范围存疑')
    if inch:
        from pin92 import inspect
        return dict(pending=False,reason='英寸结果仅用于复核，不写回毫米工单',rows=rows,decision=inspect(rows))
    return dict(pending=False,reason='请逐项对照原件',rows=rows,decision=inspect_rows(rows))

if __name__=='__main__':
    import sys,json
    print(json.dumps(parse_photo(Path(sys.argv[1]).read_bytes()),ensure_ascii=False,indent=2))
