"""Local contrast recovery. Does not generate or inpaint missing digits."""
import cv2
import numpy as np

def whiteout(data,order):
    """Flag missing ink in the actual-value band on a registered four-row grid.
    Returns None for unknown geometry. Does not try to replace a reading.
    """
    g=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_GRAYSCALE)
    if g is None or not .48<=g.shape[0]/g.shape[1]<=.53:return None
    g=cv2.resize(g,(700,354),interpolation=cv2.INTER_AREA)
    x=[131,294,456,621][order.index('X')]
    flags=[]
    for i,y in enumerate([128,188,248,308]):
        roi=g[y-18:y+24,x-29:x+48]
        center=roi[5:-7].astype(np.int16)
        blank=(np.min(roi,axis=0)>251) | ((np.ptp(center,axis=0)<=5) & (np.max(center,axis=0)<=248))
        run=max(map(len,''.join('1' if b else ' ' for b in blank).split()),default=0)
        if run>=24:flags.append(i)
    return flags

def enhance(data):
    b=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_GRAYSCALE)
    if b is None or b.size>5000000:
        raise ValueError('invalid image')
    # Estimate a locally varying white point, then boost weak strokes.
    white=cv2.dilate(b,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13)))
    ink=cv2.subtract(white,b).astype('float32')
    recovered=255-np.minimum(255,np.maximum(0,ink-1)*5.6)
    y=np.minimum(b,recovered).astype('uint8')
    return cv2.imencode('.jpg',y,[cv2.IMWRITE_JPEG_QUALITY,96])[1].tobytes()
