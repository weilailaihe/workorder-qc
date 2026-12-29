"""Post-freeze in-house simulated shift. Windows fonts, no development samples reused."""
import io,random,sys,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import cv2,numpy as np
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'app'))
from photo9 import parse_photo
def draw(i):
    r=random.Random(693538+i)
    w,h=r.choice([(1120,620),(928,560),(1024,640)])
    dx=(w-112)//3;dy=(h-95)//5
    canvas=Image.new('RGB',(w,h),'#fafafa');pen=ImageDraw.Draw(canvas)
    ref=r.choice(['arial','calibri','tahoma','consola'])
    font=ImageFont.truetype('C:/Windows/Fonts/'+ref+'.ttf',round(dy*.47))
    pen.text((58,24),'INCOMING    /    ITEM  %d    /    mm'%(9701+i),font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22),fill='black')
    names=['MIN','MAX','ACT'];order=r.sample(range(3),3)
    gold=[]
    for y in range(5):
        if y:
            minimum=r.randrange(12500,98500);maximum=minimum+r.randint(31,97)
            value=r.choice([minimum-1,minimum,maximum,maximum+2,minimum+15])
            gold.append(['%d.%03d'%divmod(n,1000) for n in (minimum,maximum,value)])
        for j,k in enumerate(order):
            x=56+dx*j;top=62+dy*y
            pen.rectangle((x,top,x+dx,top+dy),outline='#141414',width=3)
            pen.text((x+dx//2+r.randint(-8,8),top+dy//2),names[k] if y==0 else gold[-1][k],anchor='mm',font=font,fill='#232323')
    group=i%5
    if group==3:
        x=56+dx*(.5+order.index(2));y=62+dy*(r.randint(1,4)+.5)
        pen.line([(x-90,y-5),(x+65,y+3),(x-82,y+4),(x+72,y-7)],fill='#a71225',width=4)
        pen.line([(x+90,y-22),(x+122,y-27),(x+99,y+21)],fill='#a71225',width=4)
    if group==2:canvas=canvas.filter(ImageFilter.GaussianBlur(r.uniform(1.4,2.9)))
    arr=np.array(canvas)
    if group==0:
        q=r.randint(14,58)
        arr=cv2.warpPerspective(arr,cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[0,h],[w,h]]),np.float32([[q,q],[w-q,3],[0,h-4],[w-12,h-q]])),(w,h),borderValue=(185,)*3)
    if group==1:
        x,y=np.meshgrid(np.arange(w),np.arange(h));arr=(arr*(1-.58*np.exp(-((x+y*.5-r.randrange(440,870))**2/42000)))[:,:,None]).astype('uint8')
    if group==4:arr=cv2.resize(arr,(r.randrange(435,696),320),interpolation=cv2.INTER_AREA)
    buffer=io.BytesIO();Image.fromarray(arr).save(buffer,format='JPEG',quality=67)
    return buffer.getvalue(),gold,group

if __name__=='__main__':
    records=[]
    for i in range(50):
        b,gold,kind=draw(i);result=parse_photo(b)
        status='hold' if result['pending'] else 'correct' if result['rows']==gold and kind!=3 else 'unsafe'
        records.append(dict(id=i+9701,kind=kind,status=status,reason=result['reason'],sha256=hashlib.sha256(b).hexdigest(),expected=gold,read=result['rows']))
        if i<5:(R/'docs'/f'probe9-{i}.jpg').write_bytes(b)
    from collections import Counter
    print(Counter((v['kind'],v['status']) for v in records))
    path=R/'docs/hold9.json'
    if '--write' in sys.argv:path.write_text(json.dumps(records,ensure_ascii=False,indent=1),'utf8')
    else:assert records==json.loads(path.read_bytes())
