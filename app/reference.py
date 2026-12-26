"""Separate calibration examples from new API cases. No class, timestamp or score in test prompt."""
from camera import *
from functools import lru_cache
@lru_cache(maxsize=1)
def refs():
    with zipfile.ZipFile(root/'pairs.zip') as z:
        return [photos(next(x['id'] for x in load() if x['split']=='train' and x['y']==y),z)[1] for y in [0,1]]
def comparison(g):
    def crop(x):
        # Always include the same region. Display excess brightness relative to neighbors.
        src=x.astype('float32')
        v=np.maximum(0,src-np.maximum(np.roll(src,6,axis=0),np.roll(src,-6,axis=0)))
        v=np.clip(v*255/max(30,float(np.percentile(src,99.9))),0,255).astype('uint8')
        return cv2.resize(v[105:140,375:630],(765,105),interpolation=cv2.INTER_LINEAR)
    gap=np.full((14,765),80,dtype='uint8')
    a,b=refs()
    return thumb(np.vstack((crop(a),gap,crop(b),gap,crop(g))))
def new_sample():
    old={x['id'] for x in sample()}
    r=random.Random(846161)
    rows=json.loads((root/'inspection.json').read_text())['rows']
    selected=[x for y in [0,1] for x in r.sample([q for q in rows if q['y']==y and q['id'] not in old],16)]
    r.shuffle(selected)
    return selected
def evidence():
    p=root/'ref-main.jsonl'
    return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines()] if p.exists() else []
def trial(live):
    from app import app
    sel=new_sample()
    if live:
        prev=evidence()
        with zipfile.ZipFile(root/'pairs.zip') as z:
            for i,x in enumerate(sel):
                if i<len(prev):
                    assert prev[i]['id']==x['id'];continue
                g=photos(x['id'],z)[1]
                d=dict(case='C%02d'%(i+1),id=x['id'],y=x['y'],**review(g,True))
                with (root/'ref-main.jsonl').open('a',encoding='utf8') as out:out.write(json.dumps(d,ensure_ascii=False)+'\n')
                print(d['case'],d['label'],d['ms'],flush=True)
    a=evidence()
    print('actual',len(a),'tp',sum(x['y']*x['pred'] for x in a),'fp',sum((1-x['y'])*x['pred'] for x in a),'unclear',sum(x['label']=='无法判断' for x in a))
    print([sum(x['usage'][k] for x in a) for k in ('prompt_tokens','completion_tokens','total_tokens')])
if __name__=='__main__':trial(sys.argv[1:]==['--live-main'])

