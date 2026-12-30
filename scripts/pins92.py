"""NIST MACHINE.DAT held outside the repository. Dimensions are original, images are synthetic."""
import sys,json,hashlib,io,random,statistics
from pathlib import Path
from decimal import Decimal as D
from collections import Counter
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'app'))
from pin92 import load_csv,inspect
DATA='https://www.itl.nist.gov/div898/handbook/datasets/MACHINE.DAT'
HASH='5bc4c56a6609f48109cc13a85841ab0c7ee81931749229043b0a4d9566779c4d'
def digest(data):return hashlib.sha256(data).hexdigest()
def prepare(raw):
    assert digest(raw)==HASH
    csv='point,min_in,max_in,act_in\n'
    for line in raw.decode('ascii').splitlines()[25:]:
        if not line.strip():continue
        m,d,t,i,v=line.split()
        csv+=f'M{m}D{d}T{t}S{i},0.1220,0.1280,{D(v):.4f}\n'
    return csv
def image(rows,no,font):
    from PIL import Image,ImageDraw,ImageFont
    import numpy as np,cv2
    rng=random.Random(8029401+no)
    canvas=Image.new('RGB',(1100,610),'#fffefa')
    pen=ImageDraw.Draw(canvas);f=ImageFont.truetype(str(font),40)
    pen.text((62,7),'PIN  /  INCH    %02d'%no,fill='#252525',font=ImageFont.truetype(str(font),25))
    order=rng.sample([0,1,2],3)
    for j,row in enumerate([['MIN','MAX','ACT']]+rows):
        for i,k in enumerate(order):
            x=62+325*i;y=56+j*102
            pen.rectangle([x,y,x+325,y+102],outline='black',width=3)
            pen.text((x+161+rng.randint(-4,4),y+51),row[k],fill='black',font=f,anchor='mm')
    a=np.array(canvas)
    if no%3==1:
        corners=np.float32([[34,8],[1084,36],[6,594],[1054,607]])
        a=cv2.warpPerspective(a,cv2.getPerspectiveTransform(np.float32([[0,0],[1100,0],[0,610],[1100,610]]),corners),(1100,610),borderValue=(178,)*3)
    if no%3==2:a=cv2.GaussianBlur(a,(9,9),1.9)
    b=io.BytesIO();Image.fromarray(a).save(b,'JPEG',quality=52 if no%3==2 else 82)
    return b.getvalue()
def create(path,font):
    from photo91 import parse_photo
    lines=prepare(path.read_bytes());items=load_csv(lines)
    results=[]
    for start in range(0,len(items),4):
        rows=[v['source'] for v in items[start:start+4]]
        no=start//4
        raw=image(rows,no,font);got=parse_photo(raw,inch=True)
        r=got['rows'];tag='hold' if not r else 'match' if r==rows else 'wrong'
        results.append(dict(sheet=no+1,condition=['清晰','透视','模糊'][no%3],image=digest(raw),read=r,result=tag,reason=got['reason']))
        if no in [0,16,32]:(R/'docs'/f'pin92-{no}.jpg').write_bytes(raw)
    return lines,results
def summarize(lines,photo):
    items=load_csv(lines)
    assert len(items)==180 and len(photo)==45
    assert [i['point'] for i in items]==[f'M{m}D{d}T{t}S{i}' for m in range(1,4) for d in range(1,4) for t in range(1,3) for i in range(1,11)]
    for r in items:
        x=D(r['source'][2])
        lo=D('0.122');hi=D('0.128')
        expect='越限' if x<lo or x>hi else '触限' if x in (lo,hi) else '限内'
        assert r['status']==expect
        assert r['marginNm']==min(x-lo,hi-x)*25400000
    for i,f in enumerate(photo):
        original=[p['source'] for p in items[i*4:i*4+4]]
        assert f['result']==('hold' if not f['read'] else 'match' if f['read']==original else 'wrong')
        if i in (0,16,32):assert digest((R/'docs'/f'pin92-{i}.jpg').read_bytes())==f['image']
    groups=[]
    for i in range(3):
        seg=items[60*i:60*i+60];subset=photo[15*i:15*i+15]
        values=[D(v['source'][2]) for v in seg]
        # Published NIST case-study means are an independent arithmetic reference.
        assert str(round(statistics.mean(values),6))==['0.124887','0.122968','0.124022'][i]
        assert round(statistics.stdev(values)*25400,2)==D(['29.10','23.47','46.63'][i])
        groups.append(dict(machine=i+1,counts=dict(Counter(v['status'] for v in seg)),photo=dict(Counter(v['result'] for v in subset))))
    paths=[]
    for band in (2,5,10,20,30,50):
        for size in (1,4,10):
            chunks=[items[j:j+size] for j in range(0,180,size)]
            flags=[any(z['marginNm']<=band*1000 for z in block) for block in chunks]
            assert all(flag or all(z['status']=='限内' for z in block) for flag,block in zip(flags,chunks))
            paths.append(dict(band=band,size=size,total=len(chunks),dual=sum(flags)))
    return dict(source=DATA,sourceSHA=HASH,groups=groups,routes=paths,sheets=photo)
if __name__=='__main__':
    target=R/'docs/pins92.json';inp=R/'docs/pins92.csv'
    if len(sys.argv)>1:
        lines,photo=create(Path(sys.argv[1]),Path(sys.argv[2]))
        result=summarize(lines,photo)
        inp.write_bytes(lines.encode())
        target.write_text(json.dumps(result,ensure_ascii=False,indent=1),'utf8')
    else:
        result=json.loads(target.read_bytes())
        assert summarize(inp.read_text('utf8'),result['sheets'])==result
    print(result['groups'],result['routes'][:3])
