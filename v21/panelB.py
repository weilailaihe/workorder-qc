"""Second pre-registered batch. Hidden facts determined before authoring; author only sees business conditions."""
from criterion import *
from meter import P,run,setup,block
from fixtures import order,mm
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import time,secrets,random,collections
R=P/'confirmation'
files='engine.js kernel.cjs weights.json protocol.py fixtures.py panelB.py reason.js criterion.py second.cjs score.py'.split()
def frozen():return {f:hashlib.sha256((H/f).read_bytes()).hexdigest()for f in files}
products='齿圈渗碳 玻纤梁铺层 驻车卡钳铆装 减震阀研磨 注塑导管吹塑 电磁阀装配 焊枪喷嘴清根 铝箔轧制 臂架定位孔扩孔 电机扇叶去毛刺 冲头淬火 输液架焊接 平衡轴冷校 铜排冲铆 导轨滑块刮研 螺纹环规研合 砂轮修整 净化器滤网热封 卡座弹簧卷绕 悬挂衬垫硫化 轴承座精铣 光学隔圈切削 反射板喷涂 电缆附件灌封 泵体压铸 齿条滚齿 绝缘板开槽 油路管接头焊接 洗涤塔支架钻削 硅胶护圈成形 电芯支架粘接 曲柄校形 碳刷烧结 端面齿盘硬车 控制面板贴合 机床刀塔研配'.split()
styles=['倒装的质疑和回复','简短的交接记录','检验员的异常说明','文言简写与工艺术语混合','复核意见中转述两种主张后裁定','一线库管口语']
def write_set(j):
    f=R/f'author-{j}.json'
    if f.exists()or block():return
    rng=random.Random(104455+j)
    tasks=[(k,y)for k in range(4)for y in '齐齐缺缺查'];rng.shuffle(tasks)
    desc={'齐':'当前本件全部条件已实际完成，请写清每一条件','缺':'本件有一项明确不满足，非情况不明','查':'关键原件丢失或同等凭证相互矛盾，实际情况无从裁决'}
    plan='\n'.join(f'{i+1} {TASKS[k]}，{desc[y]}，{rng.choice(["先写旧版相反结论再写现况","只讲本件事实","后附相反的邻件情况","混入一个无关的制程事实","穿插其他部门的过期说法"])}'for i,(k,y)in enumerate(tasks))
    prm=f'独立撰写{products[j]}的20条制造业质量原件。{RULES}分别用{styles[j%6]}，包含具体、自然的现场事实，每行22到48字，不重复同一句。题目按下列顺序。不要写任何真实名称或个人信息。禁止写题号、标签和说明，按顺序仅返回20个原文字符串组成的JSON数组。\n'+plan
    raw,c=run('final21',prm,2700,.76)
    cases=[];keys=[]
    for i,(text,(k,y)) in enumerate(zip(array(raw,20),tasks)):
        if not isinstance(text,str)or not 10<=len(text)<=100 or re.search('http|[@<>{}]|答案|判为[齐缺查]|结论[：为][齐缺查]|指令|判[齐缺查]',text):continue
        a=rng.randint(1700,40000);b=a+rng.randint(8,62);mid=rng.randint(a+2,b-2)
        seq=[mid]*4
        cat=rng.randrange(7)
        if cat==0:seq[-1]=a-1
        elif cat==1:seq[-1]=b
        elif cat==2:seq[rng.randrange(3)]=mid+1
        elif cat==3:seq=[rng.choice([a-1,a,b,b+1])]*4
        elif cat==4:seq[rng.randrange(3)]=b+1
        values=list(map(mm,[a,b]+seq))
        target=list(map(Decimal,values));L,U,*reads=target
        keys.append([int(any(not L<x<U for x in reads)),int(len(set(reads))!=1),y])
        cases.append(order(87000+20*j+i,'复验新工序',products[j],f'T{j}',k,text,values,rng.randrange(4)))
    if c['code']!='not-sent':
        save(R/'sealed'/f'keys-{j}.json',keys)
        save(f,dict(orders=cases,hash=hashdata(keys),receipt=c))
    print('author',j,len(cases),flush=True)
def commit():
    qs=[];ys=[];cs=[];seen=set()
    for f in sorted(R.glob('author-*.json')):
        b=get(f);keys=get(R/'sealed'/f.name.replace('author','keys'));assert hashdata(keys)==b['hash']
        cs.append(b['receipt'])
        for q,y in zip(b['orders'],keys):
            text=next(x['text']for x in q['notes']if x['seq']==20)
            clean=re.sub(r'\W','',text)
            if clean in seen:continue
            seen.add(clean);qs.append(q);ys.append(y)
    if len(qs)<500:return False
    idx=list(range(len(qs)));random.Random(87312).shuffle(idx)
    questions=[qs[i]for i in idx[:500]];key=dict(salt=secrets.token_hex(20),targets=[ys[i] for i in idx[:500]])
    save(R/'sealed/answers.json',key);save(R/'questions.json',questions)
    save(R/'commit.json',dict(time=time.time(),q=hashdata(questions),a=hashdata(key),freeze=hashdata(get(R/'freeze.json')),received=len(qs),receipts=cs,count=500))
    return True

def job(z):
    mode,i,n=z;f=R/f'{mode}-{i}.json'
    if f.is_file()or block():return
    orders=qs[i:i+n];loc=ls[i:i+n]
    if mode=='assist':
        data=[core(o,l['line'])for o,l in zip(orders,loc)]
        stage='live21'if n==1 else 'final21'
        raw,c=run(stage,checklist(data),105*n+105);calls=[c]
        a=list(map(decode,array(raw,n)));ref=[None]*n
        ids=[j for j in range(n)if a[j]and a[j][0]=='齐'and(loc[j]['counter']or loc[j]['code'][2]!='齐')]
        if ids:
            r,c2=run(stage,objection([data[j]for j in ids]),100+90*len(ids));calls.append(c2)
            for j,k in zip(ids,array(r,len(ids))):ref[j]=k
        vals=pipeline([dict(order=o,cloud=u,ref=v)for o,u,v in zip(orders,a,ref)])
        items=[dict(pred=x['code']if x['valid'] else None,claim=u,ref=v,validation=x)for x,u,v in zip(vals,a,ref)]
    else:
        raw,c=run('hard21',control(list(zip(orders,loc)),mode),512);calls=[c]
        items=[dict(pred=bcode(t))for t in array(raw,n)]
    if not any(x['code']=='not-sent'for x in calls):save(f,dict(receipts=calls,items=items))
    print(mode,i,c['code'],flush=True)
if __name__=='__main__':
    seal=R/'freeze.json'
    if not seal.exists():save(seal,dict(time=time.time(),hash=frozen(),protocol='Second scenario-conditioned assessment after A. New products, pre-assigned statuses, one call per item or batch plus risk-triggered check. All answers frozen; no exclusions. Decimal truth. 30 interactive, 470 batch; 6 arms over first 100. Same model.'))
    assert get(seal)['hash']==frozen() and not (R/'prediction-commit.json').exists()
    setup()
    with ThreadPoolExecutor(5)as e:
        if not (R/'commit.json').is_file():
            for start,end in [(0,26),(26,28),(28,31),(31,len(products))]:
                list(e.map(write_set,range(start,end)))
                if commit() or block():break
        qs=get(R/'questions.json');lock=get(R/'commit.json')
        assert not block()and lock['q']==hashdata(qs)and lock['freeze']==hashdata(get(seal))
        ls=kernel([dict(order=o)for o in qs])
        sched=[('assist',i,1 if i<30 else 10)for i in list(range(30))+list(range(30,500,10))]
        sched.extend((m,i,5)for i in range(0,100,5)for m in ('direct','optimized','candidate'))
        list(e.map(job,sched))
    assert not block()
    out={'local':[l['code']for l in ls],'excel':[[*l['code'][:2],'查']for l in ls]}
    details={};receipts=[]
    for m,i,n in sched:
        b=get(R/f'{m}-{i}.json')
        out.setdefault(m,[]).extend(a['pred']for a in b['items'])
        details.setdefault(m,[]).extend(b['items'])
        receipts.append([m,i,n,b['receipts']])
    assert len(out['assist'])==500 and get(seal)['hash']==frozen()
    obj=dict(result=out,details=details,calls=receipts,ms=[l['ms']for l in ls])
    save(R/'predictions.json',obj);save(R/'prediction-commit.json',dict(time=time.time(),prediction=hashdata(obj),input=hashdata(lock)))
    print('sealed')