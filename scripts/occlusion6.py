"""Supplementary geometry shift. Run on Windows with the fonts listed below."""
import sys,io,random,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from light6 import whiteout
def create(i):
    r=random.Random(897401+i)
    w,h=700,354
    p=Image.new('RGB',(w,h),'#f5f7fa');d=ImageDraw.Draw(p)
    o=r.choice(['NLHX','HXLN','XLHN','LNXH'])
    a=r.randrange(4);offset=r.randint(-7,7)
    op=i%5
    x=[129,296,456,622][o.index('X')]+offset
    y=129+a*60
    d.rectangle((0,0,700,45),'#293e52')
    f=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',27)
    d.text((70,22),f'S{i+4200}',anchor='mm',font=f)
    d.text((628,22),'mm',anchor='mm',font=f)
    for xx,k in zip([129,296,456,622],o):
        d.text((xx,74),dict(H='High',L='Low',X='Actual',N='Nom')[k],font=f,anchor='mm',fill='#35485a')
    rows=[]
    for j in range(4):
        n=r.randrange(10600,99400);l=n-18;h=n+32;v=r.choice([l-1,h+5,n,l,h])
        rows.append([n,l,h,v])
        yy=129+j*60
        d.line((0,yy-30,699,yy-30),'#b4c5d9')
        d.text((26,yy),str(j+1),font=f,anchor='mm',fill='black')
        for xx,k in zip([129,296,456,622],o):
            t=rows[-1]['NLHX'.index(k)]
            d.text((xx+offset,yy),f'{t/1000:.3f}',font=ImageFont.truetype('C:/Windows/Fonts/'+['arialbd.ttf','consolab.ttf'][i//5%2],r.choice([28,29,31])),anchor='mm',fill='#252c32')
    if op in [0,1]:
        left=x+r.randint(-20,0)
        d.rectangle((left,y-21,left+r.randint(33,55),y+22),'white' if op==0 else '#f2f2f2')
    if op==2:p=ImageEnhance.Brightness(p).enhance(.59)
    if op==3:p=p.rotate(-1.6,resample=Image.Resampling.BICUBIC,fillcolor='white')
    if op==4:p=p.filter(ImageFilter.GaussianBlur(1.2))
    b=io.BytesIO();p.save(b,'JPEG',quality=r.choice([67,81,93]))
    return b.getvalue(),dict(order=o,idx=a,mode=op,rows=rows,serial=f'S{i+4200}')
if __name__=='__main__':
    import collections
    r=[];hits=collections.Counter()
    for i in range(500):
        b,t=create(i);f=whiteout(b,t['order'])
        hits[t['mode'],t['idx'] in f]+=1
        r.append(dict(**t,sha=hashlib.sha256(b).hexdigest(),flags=f))
    print(hits)
    Path('geometry.json').write_bytes(json.dumps(r,separators=(',',':')).encode())
