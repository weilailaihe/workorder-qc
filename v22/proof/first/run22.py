from verdict import *
import meter as m,sys
P=H/'private'
q=get(P/'questions.json');seal=get(P/'seal.json');assert hashdata(q)==seal['questions'] and len(q)==72
def invoke(stage,fn,batch,limit):
    prompt=fn(batch)
    raw,c=m.run(stage,prompt,limit)
    if c['code']!='ok':raise SystemExit('incomplete '+c['code'])
    result=array(raw,len(batch))
    if any(x==None for x in result):raise SystemExit('invalid')
    return result,c
def run():
    mode=sys.argv[1]
    m.setup()
    loc=kernel([dict(order=o)for o in q])
    batch=[core(o,r['line'])for o,r in zip(q,loc)]
    if mode=='probe':
        assert not (P/'probe.json').exists()
        data,c=invoke('probe22',judge,batch[:6],150)
        assert all(x in ('齐','缺','查')for x in data)
        save(P/'probe.json',[data,c]);print('probe',c['code'],c['fee'],c['input']+c['output']);return
    from guard import examine,unpack
    assert mode=='test'
    files=['protocol.py','kernel.cjs','engine.js','reason.js','guard.py','run22.py','verdict.py','weights.json','criterion.py','evaluate.cjs']
    freeze={k:hashlib.sha256((H/k).read_bytes()).hexdigest()for k in files}
    if (P/'freeze.json').exists():assert freeze==get(P/'freeze.json')
    else:save(P/'freeze.json',freeze)
    first,c=get(P/'probe.json');calls=[['primary',list(range(6)),c]]
    for i in range(6,len(q),6):
        raw,c=invoke('stress22',judge,batch[i:i+6],175)
        calls.append(['primary',list(range(i,i+6)),c]);first+=raw
    assert all(x in ('齐','缺','查')for x in first)
    records=[dict(claim=bind(s,q[i]['kind'],batch[i][1]),ref=None,review=None) for i,s in enumerate(first)]
    old=H.parent/'v21'
    oldloc=[json.loads(x)for x in subprocess.check_output(['node',str(old/'kernel.cjs')],input=('\n'.join(compact(dict(order=o))for o in q)+'\n').encode()).splitlines()]
    for typ,ids,func,cap in [
        ('prior',[i for i,a in enumerate(records) if needs(q[i],oldloc[i],a['claim'])],challenge,180),
        ('revision',[i for i,a in enumerate(records) if a['claim'][0]=='齐' or loc[i]['code'][2]!=a['claim'][0]],examine,1400)]:
        for j in range(0,len(ids),6):
            choose=ids[j:j+6];subset=[batch[i] for i in choose]
            raw,c=invoke('control22',func,subset,cap)
            calls.append([typ,choose,c])
            for i,x in zip(choose,raw):
                if typ=='prior':records[i]['ref']=oppose(x,batch[i][1])
                else:records[i]['review']=unpack(x,batch[i][1])
    save(P/'raw.json',dict(records=records,calls=calls))
    subprocess.run(['node',str(H/'evaluate.cjs'),str(old),str(P)],check=True)
    pred=get(P/'predictions.json')
    save(P/'prediction-commit.json',dict(predictions=hashdata(pred),raw=hashdata(get(P/'raw.json')),freeze=hashdata(freeze)))
    print('locked',len(pred),len(calls),sum(c[2]['fee']for c in calls))
if __name__=='__main__':run()
