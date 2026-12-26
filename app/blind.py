"""Locked on 2026-12-26. Only API holdout, not independent of local engineering."""
import json,zipfile,sys,statistics,collections
from pathlib import Path
root=Path(__file__).parent
def logs(f):return [json.loads(l) for l in (root/f).read_text(encoding='utf-8-sig').splitlines() if l.strip()]
def select():
    used={d['id'] for f in ['camera-main.jsonl','control-main.jsonl','ref-main.jsonl'] for d in logs(f)}
    ds=json.loads((root/'inspection.json').read_text())
    unseen=sorted([d for d in ds['rows'] if d['id'] not in used],key=lambda x:x['id'])
    assert len(used)==64 and len(unseen)==30 and ds['results']['local']['t']==.063995
    return unseen
def run():
    import app
    from camera import photos,review
    from gateways import MAIN
    import os
    assert app.cfg() and os.getenv('OPC_URL')==MAIN
    dest=root/'holdout-main.jsonl'
    seen=logs(dest.name) if dest.exists() else []
    with zipfile.ZipFile(root/'pairs.zip') as z:
        for i,d in enumerate(select()):
            if i<len(seen):assert d['id']==seen[i]['id'];continue
            g=photos(d['id'],z)[1]
            a=review(g,True)
            a.update(id=d['id'],case=f'N{i+1:02d}',local=int(d['light']>=.063995),y=d['y'])
            with dest.open('a',encoding='utf8') as fp:fp.write(json.dumps(a,ensure_ascii=False)+'\n')
            print(a['case'],a['http'],a['usage']['total_tokens'],flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['--live']:run()
    p=root/'holdout-main.jsonl'
    if p.exists():
        rows=logs(p.name);print(len(rows),collections.Counter((x['y'],x['pred'],x['local']) for x in rows),statistics.median(x['ms'] for x in rows))

