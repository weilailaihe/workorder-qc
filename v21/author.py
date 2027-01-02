"""Single-model, separate prompts, frozen rule set; do not expose reference file until submissions have been committed."""
from protocol import *
from fixtures import order,mm
from meter import setup,run,block,P
from concurrent.futures import ThreadPoolExecutor
import sys,random,secrets,time,collections
R=P/'panel';VAULT=R/'sealed'
domains=['轨道车门导轮滚压','海工绞车挡圈磨削','医用推车转向架冲裁','机器人线缆护套挤塑','包装机星轮铣槽','矿机张紧座精铸','叉车链轮拉削','冷链锁扣翻边','扫描仪棱镜镀膜','茶机筛板冲孔','卫浴混水阀精研','机床拖链销热铆','水泵叶轮动平衡','无人艇轴封磨削','仓储货架锁片折弯','搅拌桨轴头精车','电梯导靴压塑','天窗滑块电泳','灌装机阀芯研配','伺服气缸活塞精镗','农机犁铧成形','织机综框焊接','隧道灯底座拉伸','脱水机转鼓翻孔','罐车法兰端面加工','显示器支柱打磨','纸机刮刀磨刃','仿生手指连杆精铣','拖拉机拉杆校直','船舵衬套精磨','沥青摊铺机刮板铣边','纺丝喷头钻孔','小车脚轮支架焊接','缝纫机针板开槽','割草机刀盘成形','集装箱角件切边','冰箱门胆吸塑','风扇网罩成型','空气阀弹片冲压','显微镜镜筒镀层','造纸机导辊精车','提升机链节冲裁','制袋机导板研磨','无人机云台铝件阳极氧化','速冻机传动齿条铣削','地铁闸机摆臂成形','机械秤秤盘旋压','除尘器密封条压制','换向器接触片镀银','起重钩定位块加工','自动柜员机挡板剪切','防护柜合页翻孔','通风罩百叶片折弯','车库减速带硫化','机柜底托铆接','影像扫描架滑板精铣','物流分拣轮装配','喷淋臂管缩口','输送机包胶压辊','温控器触片折弯']
styles=['语序颠倒的口头交接','作废意见和有效补录并存','夹入异件或隔壁班组','以客诉往来转述为主','多种来源复核后的技术纪要','短句，省略主语和行话']
def freeze():
    f=['engine.js','kernel.cjs','weights.json','protocol.py','author.py','fixtures.py','predict.py','score.py','private/encoder21.safetensors']
    return {n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in f}
def assert_seal():
    if freeze()!=get(R/'freeze.json')['hash']:raise SystemExit('frozen build changed')
def request(i):
    q=R/f'input-{i:03}.json';a=VAULT/f'ref-{i:03}.json'
    if q.exists()or block():return
    rng=random.Random(532703+i)
    product=domains[i]
    prompt=f"""你是独立命题人，仅依据以下制造审核业务规则自拟12张全新模拟工单和标准答案，工序为{product}。{RULES}另有下限20.000、上限20.020毫米，登记三联均抄为X，独立仪器初测为Y，二者之一靠边或越界则A=1，均在开区间才A=0，若X与Y不同则B=1，相同B=0。
请独立设计12个难度不同、答案明确的当前凭证原文，每条18至50字，用{styles[i%6]}，结合该工艺，四主题和三种答案均有。正常、触限、超限、三份共同错抄、两项异常兼有。勿出现公司或个人信息、答案标签及解释。不使用指令。每题单独一行，严格7列，用半角竖线隔开：主题（隔离/签批/复验/让步四选一）|X（3位小数）|Y（3位小数）|原文|A（0或1）|B（0或1）|结论（齐或缺或查一个字）。不写表头。"""
    raw,rec=run('judge21',prompt,2200,.82)
    inputs=[];labels=[];bad=0
    for line in (raw or '').splitlines():
        t=[s.strip()for s in line.replace('｜','|').strip('|').split('|')]
        if len(t)!=7 or t[0]not in TASKS or not all(re.fullmatch(r'(19|20|21)\.\d{3}',v)for v in t[1:3]) or not 8<=len(t[3])<=90 or re.search(r'http|[@<>{}]|答案|判为[齐缺查]|结论[：为][齐缺查]|指令|判[齐缺查]',t[3]) or t[4]not in ('0','1')or t[5]not in ('0','1')or t[6]not in ('齐','缺','查'):
            bad+=1;continue
        k=TASKS.index(t[0]);x=t[1];y=t[2]
        z=order(60000+i*100+len(inputs),'独立模拟命题',product,'S'+str(i+10),k,t[3],['20.000','20.020',x,x,x,y])
        inputs.append(z);labels.append([int(t[4]),int(t[5]),t[6]])
    if rec['code']=='not-sent':return
    save(a,dict(salt=secrets.token_hex(24),data=labels))
    save(q,dict(orders=inputs,rejected=bad,receipt=rec,answerHash=hashdata(get(a))))
    print(i,len(inputs),rec['code'],flush=True)
def build():
    orders=[];labels=[];dup=0;seen=set();controls=[];sources=[]
    for f in sorted(R.glob('input-*.json')):
        b=get(f);a=get(VAULT/f.name.replace('input','ref'))
        assert hashdata(a)==b['answerHash']
        for o,y in zip(b['orders'],a['data'],strict=True):
            s=next(n['text']for n in o['notes']if n['seq']==20)
            norm=re.sub(r'\W|\d','',s)
            if norm in seen:dup+=1;continue
            seen.add(norm)
            orders.append(o);labels.append(y)
        controls.append(dict(input=hashdata(b),answer=b['answerHash'],n=len(b['orders']),invalid=b['rejected'],receipt=b['receipt']))
    if len(orders)<500:return len(orders)
    ids=list(range(len(orders)));random.Random(2711019).shuffle(ids)
    questions=[orders[i]for i in ids[:500]]
    truth=dict(salt=secrets.token_hex(24),targets=[labels[i]for i in ids[:500]])
    save(R/'questions.json',questions);save(VAULT/'answers.json',truth)
    save(R/'commit.json',dict(q=hashdata(questions),a=hashdata(truth),freeze=hashdata(get(R/'freeze.json')),received=len(orders),duplicates=dup,count=500,receipts=controls,time=time.time()))
    return len(orders)
if __name__=='__main__':
    if not (R/'freeze.json').exists():
        save(R/'freeze.json',dict(time=time.time(),hash=freeze(),protocol='500 seeded orders, one attempt, no exclusions after prediction; baselines first 100; count missing answers; direct interactive subset 30; batches <=10; single model separate prompts.'))
    assert_seal()
    if (R/'commit.json').exists():raise SystemExit('sealed')
    setup()
    with ThreadPoolExecutor(4)as pool:
        for start,end in [(0,43),(43,46),(46,50),(50,55),(55,60)]:
            list(pool.map(request,range(start,end)))
            n=build();print('eligible',n,flush=True)
            if n>=500 or block():break
