"""Fixed 504 independent simulated cards. Only images enter the reader."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from pathlib import Path
import io,sys,hashlib,random,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from light6 import enhance
from form5 import ORDERS
def one(i):
    r=random.Random(1602549+i)
    order=r.choice(ORDERS);unit=r.choice(['um','mm','mm'])
    card=Image.new('RGB',(700,354),'white')
    d=ImageDraw.Draw(card)
    def put(x,y,s,sz=27,font='consola.ttf',color='#122533'):
        d.text((x,y),s,anchor='mm',font=ImageFont.truetype('C:/Windows/Fonts/'+font,sz),fill=color)
    sid=f'S{i+2100:04d}'
    d.rectangle((0,0,700,44),fill='#183753')
    put(82,22,sid,31,color='white');put(340,22,'QA SHEET  /  SIM',22,color='white');put(628,22,unit,27,color='white')
    xs=[131,294,456,621]
    for x,k in zip(xs,order):put(x,73,dict(X='Actual',H='High',L='Low',N='Nom')[k])
    rows=[];a=r.randrange(4)
    for j in range(4):
        y=128+j*60
        d.line((0,y-29,698,y-29),'#7a8ca0',2)
        put(25,y,str(j+1),21)
        n=r.randrange(16002,92800);l=n-r.randrange(9,85);h=n+r.randrange(8,89)
        v=r.choice([l,h,l-1,h+1,l-r.randrange(2,13),h+r.randrange(2,14),n,n+2])
        rows.append([n,l,h,v])
        for x,k in zip(xs,order):
            t=rows[-1]['NLHX'.index(k)]
            put(x,y,str(t) if unit=='um' else f'{t/1000:.3f}',32,['consola.ttf','courbd.ttf','arial.ttf'][i//6%3])
    x=xs[order.index('X')]+r.randint(9,30);y=128+a*60
    mask=Image.new('L',card.size);m=ImageDraw.Draw(mask)
    mode=i%6
    if mode==5:m.rectangle((x-14,y-22,x+36,y+22),255)
    else:
        m.ellipse((x-32,y-43,x+32,y+43),[196,219,234,243,251][mode])
        mask=mask.filter(ImageFilter.GaussianBlur(r.choice([6,8,9])))
    return Image.composite(Image.new('RGB',card.size,'white'),card,mask),dict(id=sid,order=order,unit=unit,rows=rows,affected=a,severity=mode)
def seal(folder):
    folder.mkdir(exist_ok=True);manifest=[]
    for i in range(84):
        sheet=Image.new('RGB',(1420,1092),'#838b90');rows=[]
        for j in range(6):
            card,t=one(i*6+j);rows.append(t);sheet.paste(card,(720*(j%2),369*(j//2)))
        f=io.BytesIO();sheet.save(f,'JPEG',quality=95);raw=f.getvalue();item=dict(items=rows)
        for name,data in [('raw',raw),('gain',enhance(raw))]:
            item[name]=hashlib.sha256(data).hexdigest()
            (folder/f'{name}{i}.jpg').write_bytes(data)
        manifest.append(item)
    encoded=json.dumps(manifest,separators=(',',':')).encode()
    (folder/'truth.json').write_bytes(encoded)
    print(hashlib.sha256(encoded).hexdigest())
if __name__=='__main__':seal(Path('glare'))
