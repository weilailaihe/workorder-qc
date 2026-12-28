"""Wire pairs with whole-length views and enlarged conductors, unlabelled."""
from pathlib import Path
from PIL import Image,ImageEnhance,ImageDraw
import json,sys,hashlib,zipfile,io
def prompt():
    return """剥线端检查。图中A、B各一件，每件左为原始全长，右为同一件拉宽增强，不是另一件。请自上而下追踪每根铜丝到黄色绝缘层，尤其核查中段是否有短线头突然终止。先判断外逸长股，再判断截断短股。2=有铜丝明显从侧面分离或突出到线束末端之外；1=在主体轮廓内或边缘有股线中途被切断、短于其它股，不能仅凭粗细或正常散开判定；0=完整无明显切断和外逸。只返回JSON {"labels":[A整数类别,B整数类别],"basis":["A的局部形态证据","B的局部形态证据"]}，每项证据不超过40字。"""
def build(archive,folder):
    z=zipfile.ZipFile(archive)
    paths={hashlib.sha256(z.read(n)).hexdigest():n for n in z.namelist() if '/test/' in n and n.endswith('.jpg')}
    test=[s for row in json.loads((Path(__file__).resolve().parents[1]/'docs/photos6.json').read_bytes()) if row['ref']['kind']=='wire' for s,y in row['ref']['items']]
    assert len(test)==300
    folder.mkdir(exist_ok=True)
    for i in range(150):
        pic=Image.new('RGB',(1240,1144),'#eef2f4');draw=ImageDraw.Draw(pic)
        for j,s in enumerate(test[2*i:2*i+2]):
            im=Image.open(io.BytesIO(z.read(paths[s]))).convert('RGB')
            x=620*j
            draw.text((x+310,24),'AB'[j],font_size=36,anchor='mm',fill='black')
            pic.paste(im.resize((182,1079)),(x+8,54))
            pic.paste(ImageEnhance.Contrast(im).enhance(1.45).resize((400,1079),Image.Resampling.LANCZOS),(x+196,54))
        pic.save(folder/f'{i}.jpg','JPEG',quality=96)
if __name__=='__main__':build(sys.argv[1],Path('twins'))
