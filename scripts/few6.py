"""One held-out target per board. Reference thumbnails are disjoint by digest."""
import hashlib,zipfile,json,io
from PIL import Image,ImageDraw
from pathlib import Path
def prompt():
    return '这是一张冷轧钢板缺陷比对图。前七张编号0至6为已知参考，各类一张；仅右下角问号为新检测图。可结合纹理、方向、形态和分布相似性，不能把表面反光当作病因。类别0夹杂、1凹痕、2油斑、3浅坑、4冲孔、5线性划痕、6花斑。仅输出JSON {"choice":最可能的类别整数,"next":次选类别整数,"why":"指出与次选辨别的局部形态证据，不超过45字","check":"下一步拍摄或复核建议，不超过25字"}。'
def boards(archive,folder):
    z=zipfile.ZipFile(archive);idx={}
    for n in sorted(z.namelist()):
        if not n.endswith('.txt') or '/label/' not in n:continue
        labels=set(int(a.split()[0]) for a in z.read(n).decode().splitlines() if a.strip())
        if len(labels)!=1:continue
        src=n.replace('/label/','/image/').replace('.txt','.jpg')
        idx[hashlib.sha256(z.read(src)).hexdigest()]=(src,labels.pop())
    test=[o['sha'] for o in json.loads((Path(__file__).resolve().parents[1]/'docs/steel6.json').read_bytes())['cases']]
    train=sorted(set(idx)-set(test))
    # First digest per label without looking at accuracy.
    refs=[next(s for s in train if idx[s][1]==k) for k in range(7)]
    folder.mkdir(exist_ok=True)
    for i,t in enumerate(test):
        pic=Image.new('RGB',(1632,900),'#eef2f4');draw=ImageDraw.Draw(pic)
        for j,s in enumerate(refs+[t]):
            x,y=j%4*408,j//4*450
            draw.text((x+204,y+22),str(j) if j<7 else '?',font_size=34,anchor='mm',fill='black')
            pic.paste(Image.open(io.BytesIO(z.read(idx[s][0]))).convert('RGB'),(x+4,y+46))
        pic.save(folder/f'{i}.jpg','JPEG',quality=95)
    (folder/'refs.json').write_text(json.dumps(refs))
if __name__=='__main__':
    import sys
    boards(sys.argv[1],Path('boards'))
