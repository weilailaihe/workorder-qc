from pathlib import Path
from PIL import Image,ImageEnhance
import json,hashlib
from make_cards import make
def generate():
 d=json.loads(Path('digits.json').read_text())
 rows=[]
 for i in range(72,108):
    c=make(i,d)
    f=Path('cards',c['id']+'.jpg')
    p=Image.open(f).convert('RGB')
    p=ImageEnhance.Contrast(p).enhance(.62)
    p=ImageEnhance.Brightness(p).enhance(.85)
    p=p.resize((p.width*4//5,p.height*4//5))
    p.save(f,quality=62)
    c['sha']=hashlib.sha256(f.read_bytes()).hexdigest()
    rows.append(c)
 Path('hold.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':generate()
