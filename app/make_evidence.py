import json,base64
from pathlib import Path
from quality import check_mm
from bench import fixture
def read(f):return json.loads(Path(f).read_text(encoding='utf8'))
d=read('eval-D-20261220-125653.json')
h=read('eval-H-20261220-125732.json')
p=read('photo-P01.json')
rows=d+h+[p]
for r in rows:
    r['calc']=(check_mm(r['note']) or {}).get('label','')
    f=r['image']
    if f:
        jpg=f.endswith('.jpg')
        data=Path(f).read_bytes() if jpg else fixture(f)
        r['pic']='data:image/'+('jpeg' if jpg else 'png')+';base64,'+base64.b64encode(data).decode()
template=Path('evidence.tpl').read_text(encoding='utf-8-sig')
Path('evidence.html').write_text(template.replace('DATA_HERE',json.dumps(rows,ensure_ascii=False).replace('<',r'\u003c')),encoding='utf8')

