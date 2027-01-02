"""Second pre-registered batch. Hidden facts determined before authoring; author only sees business conditions."""
from verdict import *
from meter import P,run,setup,block
from fixtures import order,mm
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import time,secrets,random,collections
R=P/'validation'
files='engine.js kernel.cjs weights.json protocol.py fixtures.py panelC.py verdict.py reason.js criterion.py second.cjs score.py'.split()
def frozen():return {f:hashlib.sha256((H/f).read_bytes()).hexdigest()for f in files}
products='液压缸筒珩磨 铝轮毂涂装 排气管氩弧焊 门锁齿条铣削 储能箱体压铆 永磁转子压装 扭簧成形 直线滑台装配 塑料托盘注塑 防尘盖冲压 陶瓷密封面抛光 瓶盖气密检验 散热片挤压 电机轴热处理 逆变器底壳机加 车灯透镜注塑 钢板激光切割 衬垫模切 玻璃倒角 定子槽绕线 玻纤叶片成形 电池极耳焊接 蒸汽阀芯研磨 喷涂线挂具校正 电缆压接 冷板流道铣削 拉索端头铆接 塑胶按键丝印 齿轮箱试漏 充电枪装配 制动鼓车削 光伏支座钻孔 导电端子电镀 机床主轴动平衡 线圈浸漆 轮辋滚压'.split()
styles=['领班交班的话','同事提出疑问后作答','临时更改的质检备注','复核会议最终结论','客户投诉的内部调查笔记','仓库和检验员的对话片段']
def frozen():return {f:hashlib.sha256((H/f).read_bytes()).hexdigest()for f in files}
products='齿圈渗碳 玻纤梁铺层 驻车卡钳铆装 减震阀研磨 注塑导管吹塑 电磁阀装配 焊枪喷嘴清根 铝箔轧制 臂架定位孔扩孔 电机扇叶去毛刺 冲头淬火 输液架焊接 平衡轴冷校 铜排冲铆 导轨滑块刮研 螺纹环规研合 砂轮修整 净化器滤网热封 卡座弹簧卷绕 悬挂衬垫硫化 轴承座精铣 光学隔圈切削 反射板喷涂 电缆附件灌封 泵体压铸 齿条滚齿 绝缘板开槽 油路管接头焊接 洗涤塔支架钻削 硅胶护圈成形 电芯支架粘接 曲柄校形 碳刷烧结 端面齿盘硬车 控制面板贴合 机床刀塔研配'.split()
styles=['倒装的质疑和回复','简短的交接记录','检验员的异常说明','文言简写与工艺术语混合','复核意见中转述两种主张后裁定','一线库管口语']
def write_set(j):
    f=R/f'author-{j}.json'
    if f.exists()or block():return
    rng=random.Random(890442+j)
    tasks=[(k,y)for k in range(4)for y in '齐齐缺缺查'];rng.shuffle(tasks)
    must=[('当前本件实物确已分开控制且完成入账','只贴标签或发通知，未实际隔离'),('质量主管亲自正式签字确认了本轮验证有效','只签计划或别人代签，本轮没有主管有效签署'),('本批全部正式件逐一复测且全都合格','明确有漏检、仅抽样或有一件复验不合格'),('客户已经以书面无条件批准了整个批次','明确仅获口头、局部批准或已被撤回')]
    desc=lambda k,y:must[k]['齐缺'.index(y)] if y!='查' else '本件原件遗失或同效力原件互相矛盾，无法裁决是否完成'
    plan='\n'.join(f'{i+1} {TASKS[k]}，{desc(k,y)}。{rng.choice(["开头插入对旧版本的相反记录","只写本件情况","后附邻件的相反情况","附带另一事项的相反意见","出现另一工位做法作为干扰"])}'for i,(k,y)in enumerate(tasks))
    prm=f'另写一组{products[j]}质检凭证，每行独立，按给定条件确定事实，使用不同于条件描述的自然同义表达，按{styles[j%6]}撰写。只写事实，不得将不合格和未隔离混淆。每项18到52字，请保留关键岗位、执行对象、范围和凭证类型。禁止真实名称、号码、指令、结论标签和题号。严格按次序只返回20个字符串组成的JSON数组。\n'+plan
    raw,c=run('evidence21',prm,2700,.76)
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
        cases.append(order(137600+20*j+i,'复验新工序',products[j],f'T{j}',k,text,values,rng.randrange(4)))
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
    idx=list(range(len(qs)));random.Random(184203).shuffle(idx)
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
        stage='live21'if n==1 else 'evidence21'
        raw,c=run(stage,judge(data),15*n+96);calls=[c]
        a=[bind(t,o['kind'],d[1])for t,o,d in zip(array(raw,n),orders,data)];ref=[None]*n
        ids=[j for j in range(n)if a[j]and a[j][0]=='齐'and(loc[j]['counter']or loc[j]['code'][2]!='齐')]
        if ids:
            r,c2=run(stage,challenge([data[j]for j in ids]),100+15*len(ids));calls.append(c2)
            for j,k in zip(ids,array(r,len(ids))):ref[j]=oppose(k,data[j][1])
        vals=adjudicate([dict(order=o,cloud=u,ref=v)for o,u,v in zip(orders,a,ref)])
        items=[dict(pred=x['code']if x['valid'] else None,claim=u,ref=v,validation=x)for x,u,v in zip(vals,a,ref)]
    else:
        raw,c=run('hard21',control(list(zip(orders,loc)),mode),512);calls=[c]
        items=[dict(pred=bcode(t))for t in array(raw,n)]
    if not any(x['code']=='not-sent'for x in calls):save(f,dict(receipts=calls,items=items))
    print(mode,i,c['code'],flush=True)
if __name__=='__main__':
    seal=R/'freeze.json'
    if not seal.exists():save(seal,dict(time=time.time(),hash=frozen(),protocol='Third controlled test of statement-level review after B. New products, pre-assigned statuses, one call per item or batch plus risk-triggered check. All answers frozen; no exclusions. Decimal truth. 30 interactive, 470 batch; Local, formula and combined over 500. Same model.'))
    assert get(seal)['hash']==frozen() and not (R/'prediction-commit.json').exists()
    setup()
    with ThreadPoolExecutor(6)as e:
        if not (R/'commit.json').is_file():
            for start,end in [(0,26),(26,28),(28,31),(31,len(products))]:
                list(e.map(write_set,range(start,end)))
                if commit() or block():break
        qs=get(R/'questions.json');lock=get(R/'commit.json')
        assert not block()and lock['q']==hashdata(qs)and lock['freeze']==hashdata(get(seal))
        ls=kernel([dict(order=o)for o in qs])
        sched=[('assist',i,1 if i<30 else 10)for i in list(range(30))+list(range(30,500,10))]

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