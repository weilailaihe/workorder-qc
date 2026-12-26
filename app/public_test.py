import json,sys
from bench import Path,app,io,TemporaryDirectory,datetime
names=['Metal_burr','Foundry_defect_blowhole','Tapping_with_burr']
with TemporaryDirectory() as td:
    app.config.update(DB=td+'/photo.db',TESTING=True,SERVER_NAME='127.0.0.1:5189')
    c=app.test_client()
    for n,name in enumerate(names,1):
        p=Path(name+'.jpg')
        out=Path('photo-P0'+str(n)+'.json')
        if not p.exists() or out.exists():continue
        data=dict(note='请仅依据照片初筛金属件的可见缺陷。',demo='on',file=(io.BytesIO(p.read_bytes()),'part.jpg'),online='on')
        d=c.post('/api',data=data,headers={'X-QC':'1'}).get_json()
        log=d['log']
        r=dict(case='P0'+str(n),synthetic=False,note=d['note'],image=p.name,expected='气孔' if n==2 else '毛刺',offline='待复核',final=d['kind'],evidence=d['evidence'],**log)
        r.update(r.pop('usage',None) or {})
        print(r,flush=True)
        out.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')

