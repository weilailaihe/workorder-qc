"""Reproducible four-row inspection forms. Synthetic values, no customer data."""
import random,io,base64,hashlib
from PIL import Image,ImageDraw,ImageFont
from work8 import MORE
from form5 import ORDERS
def forms():
    rng=random.Random(324490)
    for i in range(40):
        station,items,*_=MORE[i%12]
        order=ORDERS[i%8];serial=f'S{6010+i}'
        unit='mm' if i%3 else 'um'
        raw=[];rows=[];codes=[];delta=[]
        for j in range(4):
            n=rng.randint(21111,95555);a=n-rng.randint(5,30);b=n+rng.randint(7,30)
            x=[a-1,b,b+5,n][(j+i)%4]
            raw.append(dict(N=n,L=a,H=b,X=x))
            rows.append([f'{v/1000:.3f}' for v in (a,b,x)])
            codes.append('L' if x<a else 'H' if x>b else 'B' if x==b else 'N')
            delta.append(max(0,a-x,x-b))
        issue=items.split()[i%5]+'复查，换班时交接记录未签字。'
        source=dict(claim='unknown',gauge='valid')
        if i%5==0:source['claim']='pass'
        if i%5==1:
            source['reference']=[r+['mm'] for r in rows]
            source['reference'][1][2]=f"{(raw[1]['X']+1)/1000:.3f}"
        if i%5==2:source['gauge']='expired'
        yield dict(mode='sheet',station=station,note=issue,serial=serial,order=order,**source),dict(codes=codes,delta=delta,rows=rows,raw=raw,unit=unit,conflict=i%5<3)
def make(item,gold,font):
    im=Image.new('RGB',(1400,708),'white');d=ImageDraw.Draw(im)
    f=ImageFont.truetype(font,51);label=ImageFont.truetype(font,42)
    d.text((30,10),item['serial'],font=f,fill='black')
    d.text((1310,10),gold['unit'],font=f,fill='black',anchor='ra')
    for j,k in enumerate(item['order']):
        x=[262,588,912,1242][j]
        d.text((x,147),k,anchor='mm',font=label,fill='black')
        for row,record in enumerate(gold['raw']):
            v=record[k]
            val=f'{v/1000:.3f}' if gold['unit']=='mm' else str(v)
            d.text((x,258+120*row),val,font=f,anchor='mm',fill='black')
    for i in range(4):d.text((40,258+120*i),str(i+1),font=label,anchor='mm',fill='black')
    for x in [92,425,750,1075,1397]:d.line((x,91,x,679),fill='#8997a5',width=2)
    for y in [91,198,318,438,558,678]:d.line((2,y,1397,y),fill='#8997a5',width=2)
    buf=io.BytesIO();im.save(buf,'PNG')
    return buf.getvalue()
