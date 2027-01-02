"""Offline recomputation of all long-queue experiments from the generated documents and the returned text."""
from arena import *
import subprocess,threading,math
def receipt(r,prompt,allow_limit=False):
    assert hashlib.sha256(prompt.encode()).hexdigest()[:12]==r['id'].split('-')[-1],r['id']
    fee=((r['ins']-r['cached'])*1.1+r['cached']*.02+r['outs']*4.4)*1e-6
    assert abs(fee-r['fee'])<.0000001 and (r['code']=='ok' or (allow_limit and r['code']=='limit'))
def accounting(log):
    # Request suffixes supplied by the gateway may collide. Link using arm, group, size and prompt hash.
    by=collections.defaultdict(collections.Counter)
    codes=collections.Counter()
    ids=set()
    for r in log:
        a,j,n,arm,h=r['id'].split('-')
        assert a in ['queue','gauge'] and r['id'] not in ids and len(h)==12
        assert int(j)>=0 and 0<int(n)<=4000 and r['code']!='reserved'
        assert all(isinstance(r[k],int)and r[k]>=0 for k in ('ins','outs','cached'))
        assert 0<=r['cached']<=r['ins']
        ids.add(r['id']);codes[r['code']]+=1
        cost=((r['ins']-r['cached'])*1.1+r['cached']*.02+r['outs']*4.4)*1e-6
        assert abs(cost-r['fee'])<.0000001
        if r['code']=='ok':assert r['ins'] and isinstance(r['body'],str)
        by['-'.join([a,n,arm])].update(jobs=1,replies=int(r['code']=='ok'),tokens=r['ins']+r['outs'],feeNano=round(cost*1e9))
    return dict(count=len(ids),codes=codes,by=by,feeNano=sum(d['feeNano']for d in by.values()),digest=hashlib.sha256(compact(log).encode()).hexdigest())
def compare(rows,n,validate=False):
    q,_=inputs()
    gold=get(H/'proof/answers.json');pred=get(H/'proof/predictions.json')
    index={}
    for r in rows:
        if not r['id'].startswith('queue-')or r['code']!='ok':continue
        _,g,size,arm,tail=r['id'].split('-')
        if int(size)==n:index[int(g),arm]=r
    eligible=sorted({i for i,a in index if (i,'raw')in index and (i,'sorted')in index})
    score={'raw':collections.Counter(),'sorted':collections.Counter(),'mapped':collections.Counter()}
    data=[];groups=[];timing=collections.defaultdict(list)
    if validate:js=subprocess.Popen(['node',str(H/'link23.js')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
    try:
     for g in eligible:
        cells=[]
        for arm in ['raw','sorted']:
            text,focus,anchors,docs=prepare(g,n,arm)
            r=index[g,arm];receipt(r,text);timing[arm].append(r['wall'])
            answers=decode(r['body'])or [[None,None]]*6
            asks=[[q[i][k]for k in ['lot','station','part','rev']] for i in focus]
            sources={x[0]:x for x in docs}
            if validate:
                z=memoryview((compact([docs,asks])+'\n').encode())
                while len(z):z=z[js.stdin.write(z):]
                assert json.loads(js.stdout.readline())==anchors
            positions={x[0]:j for j,x in enumerate(docs)}
            for j,i in enumerate(focus):
                if arm=='raw':
                    p=pred[i];y=gold[i]['y']
                    assert sources[anchors[j]][-1]==q[i]['notes'][p['line']-1]['text']
                    cells.append(dict(i=i,topic=q[i]['kind'],id=q[i]['id'],g=g,y=y,anchor=anchors[j],mapped=[anchors[j],p['code'][2]],pos=positions[anchors[j]]+1))
                src,z=answers[j];x=sources.get(src)
                why='内容错误'if src==anchors[j]and z!=cells[j]['y']else '命中' if src==anchors[j]else '格式无效'if not src else '编号不存在' if not x else '早先原件' if x[1:5]==asks[j] else '对象不符'
                cells[j][arm]=[src,z,why,positions[anchors[j]]+1,r['tail']]
        for cell in cells:
            for arm in score:
                c=score[arm];source,label=cell[arm][:2];ok=source==cell['anchor'];correct=ok and label==cell['y']
                c.update(total=1,source=int(ok),correct=int(correct),unsafe=int(label=='齐'and cell['y']!='齐'),wrong_source_same=int(not ok and label==cell['y']))
                if arm!='mapped':c[cell[arm][2]]+=1
        groups.append([sum(x[a][:2]==[x['anchor'],x['y']]for x in cells)for a in score])
        data.extend(cells)
    finally:
     if validate:js.stdin.close();assert js.wait()==0
    for a in timing:
        score[a]['median']=statistics.median(timing[a]);score[a]['cost']=round(sum(index[g,a]['fee']for g in eligible),7)
        score[a]['p95']=sorted(timing[a])[math.ceil(.95*len(eligible))-1]
    return dict(account=accounting(rows),score=score,groups=groups,records=data,unpaired=len([g for g,a in index if a in ['raw','sorted'] and g not in eligible]))
if __name__=='__main__':
    rows=get(H/'evidence/wide-calls.json')
    s=compare(rows,2496,True)
    print('Paired folders:',len(s['groups']),s['score'])
    assert s==get(H/'evidence/wide.json')