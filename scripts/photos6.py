"""Prepare de-identified panels. Inputs are local copies of the credited datasets."""
from PIL import Image,ImageDraw
from pathlib import Path
import json,hashlib,zipfile,random,io,sys
HINT={'wire':'剥线端。0 线束齐整；1 有铜丝切断或短于其他线股；2 一股或多股被拉出明显长于其余或张开。',
'press':'右机位钣金局部。0 无独立横向短透光带；1 有短透光带，疑似裂纹。忽略贯通反光长边。',
'strip':'冷轧表面。0 夹杂（暗块状斑点）；1 凹痕（直细凹槽）；2 油斑（周期点状）；3 浅坑；4 冲孔；5 线性划痕；6 花斑（晕染变色）。'}
def ask(k):
    return HINT[k]+'按图中编号01到06各选一个整数类别，不清时填-1。不猜测工艺原因。仅输出JSON对象 {"labels":[6个整数],"visible":[6个可见依据，每项15字内]}。'
def build(folder,inputs):
    rng=random.Random(684151);folder.mkdir(exist_ok=True);out=[]
    def read(z,n):return Image.open(io.BytesIO(z.read(n))).convert('RGB')
    for kind in ['wire','press','strip']:
        if kind=='wire':
            z=zipfile.ZipFile(inputs/'wires.zip')
            rows=[(n,['good','cut_strands','pulled_strands'].index(n.split('/')[-2])) for n in sorted(z.namelist()) if '/test/' in n and n.endswith('.jpg')]
            size=(950,190)
        if kind=='press':
            z=zipfile.ZipFile(inputs/'pairs.zip')
            rows=[(x['id']+'1.png',x['y']) for x in json.loads(z.read('meta.json')) if x['split']!='test']
            assert len(rows)==218
            size=(680,185)
        if kind=='strip':
            z=zipfile.ZipFile(inputs/'CR7-DET.zip')
            groups=[[] for i in range(7)]
            for n in sorted(z.namelist()):
                if '/label/' in n and n.endswith('.txt'):
                    labels=set(int(x.split()[0]) for x in z.read(n).decode().splitlines() if x.strip())
                    if len(labels)==1:groups[labels.pop()].append(n.replace('/label/','/image/').replace('.txt','.jpg'))
            rows=[(n,k) for k,g in enumerate(groups) for n in rng.sample(g,30)]
            size=(398,398)
        rng.shuffle(rows)
        for j in range(len(rows)//6):
            w,h=size;cols=2 if kind=='strip' else 1
            panel=Image.new('RGB',((w+60)*cols,(h+6)*(6//cols)),'#e0e5e9');d=ImageDraw.Draw(panel);data=[]
            for i,(n,y) in enumerate(rows[6*j:6*j+6]):
                p=read(z,n)
                if kind=='wire':p=p.transpose(Image.Transpose.ROTATE_90)
                if kind=='press':p=p.crop((350,84,650,160))
                scale=min(w/p.width,h/p.height)
                p=p.resize((round(p.width*scale),round(p.height*scale)),Image.Resampling.LANCZOS)
                l=(i%cols)*(w+60);t=(i//cols)*(h+6)
                d.text((l+24,t+h//2),f'{i+1:02}',fill='black',anchor='mm',font_size=28)
                panel.paste(p,(l+55+(w-p.width)//2,t+(h-p.height)//2))
                data.append([hashlib.sha256(z.read(n)).hexdigest(),y])
            b=io.BytesIO();panel.save(b,'JPEG',quality=94);pic=b.getvalue()
            (folder/f'{kind}{j}.jpg').write_bytes(pic)
            out.append(dict(kind=kind,id=j,sha=hashlib.sha256(pic).hexdigest(),items=data))
    encoded=json.dumps(out,separators=(',',':')).encode()
    (folder/'truth.json').write_bytes(encoded);print(len(out),hashlib.sha256(encoded).hexdigest())
if __name__=='__main__':build(Path('panels'),Path(sys.argv[1]))
