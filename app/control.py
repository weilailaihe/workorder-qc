"""Same 32 C samples, original single-image prompt. No reference and no precomputed scores."""
from reference import new_sample
from camera import root,photos,review,zipfile,json,sys
def rawlog():
    f=root/'control-main.jsonl'
    return [json.loads(l) for l in f.read_text(encoding='utf8').splitlines()] if f.exists() else []
if __name__=='__main__' and sys.argv[1:]==['--live-main']:
    import app
    prev=rawlog()
    with zipfile.ZipFile(root/'pairs.zip') as z:
        for i,x in enumerate(new_sample()):
            if i<len(prev):
                assert prev[i]['id']==x['id'];continue
            d=dict(case='A%02d'%(i+1),id=x['id'],y=x['y'],**review(photos(x['id'],z)[1]))
            with (root/'control-main.jsonl').open('a',encoding='utf8') as out:out.write(json.dumps(d,ensure_ascii=False)+'\n')
            print(d['case'],d['label'],flush=True)

