"""Prespecified external-validity probes on the sealed questions, independent of correctness or labels.
A single-order profile, plus two finite queues of historically plausible matching candidates.
The long task does not feed answers back to prediction and does not affect the primary study.
"""
from sealing import *
from prompts import engine
from verdict import judge
from random import Random
from concurrent.futures import ThreadPoolExecutor
def selection(questions):
 pick=[];seen=set()
 for i,o in enumerate(questions):
    row=next(n for n in o['notes']if n['source']=='R'+o['part'])
    k=(o['kind'],row['text'])
    if k in seen:continue
    seen.add(k);pick.append(i)
    if len(pick)==120:break
 assert len(pick)==120
 return pick
def records(qs,i,size,idx):
 q=qs[i];key=[q[k]for k in ('lot','station','part','rev')]
 rng=Random(773101+i);code=lambda s:'QR'+str(s)
 pool=rng.sample(range(170000,970000),size)
 n=q['notes'][idx-1];seq=n['seq'];anchor=code(pool[0]);payload=[[anchor,*key,seq,n['text']]]
 for j in range(1,size):
    alt=key.copy();a=j%5
    if a==0:alt[a]='YC'+str(100000+(int(key[0][2:])-100000+rng.randint(1,80))%900000)
    if a==1:alt[a]=rng.choice([x for x in ['分选岛','清洁线','珩磨区','终拧台'] if x!=key[a]])
    if a==2:alt[a]='Q'+str(int(key[a][1:])+rng.choice([-1,1,2,-3]))
    if a==3:alt[a]='V'+str(int(key[a][1:])+rng.choice([-1,1]))
    no=rng.randint(3,110) if a!=4 else rng.randint(1,seq-1)
    other=qs[rng.randrange(len(qs))];text=rng.choice(other['notes'])['text']
    payload.append([code(pool[j]),*alt,no,text])
 rng.shuffle(payload)
 assert max((x for x in payload if x[1:5]==key),key=lambda x:x[5])[0]==anchor
 return payload,anchor,key
def make(qs,i,m,idx):
 if m=='single':return judge([core(qs[i],idx)]),None
 items,anchor,key=records(qs,i,int(m),idx)
 return SYSTEM+RULES+'请先精确匹配本单批号、工位、件号、修订号，四项都相同的候选中，只读登记序号最大的原件。务必仔细比较所有同号项。仅输出一行JSON数组，只允许两个字符串，例如 ["QR000000","查"]。第一项该原件编号，第二项该原件所问主题的结论字齐缺查之一。'+compact([key,TASKS[qs[i]['kind']],['原件编号','批号','工位','件号','修订号','登记序号','正文'],items]),anchor
def decoded(raw,m):
 try:r=json.loads(raw)
 except (TypeError,ValueError):r=None
 if m!='single'and isinstance(r,list)and len(r)==1 and isinstance(r[0],list):r=r[0]
 if (type(r)!=list or len(r)!=(1 if m=='single'else 2) or r[-1]not in ['齐','缺','查']):return None,None
 return (None if m=='single'else r[0]),r[-1]
def tasks(qs):
 ids=selection(qs)
 return [(j,m)for j in ids for m in (['single','32','192']if j in ids[:24]else['single'])]
def run():
 import meter
 verified();assert not(F/'shift-lock.json').exists()
 seal=get(F/'seal.json');qs=unlock('questions',seal['questions']);indices=selection(qs)
 lines={i:x['line']for i,x in zip(indices,engine([dict(order=qs[i])for i in indices]))}
 meter.setup()
 def task(pair):
    i,m=pair;dest=H/'private/shift'/f'{i}-{m}.json'
    if dest.exists():return get(dest)
    prompt,_=make(qs,i,m,lines[i])
    raw,c=meter.run('shift23',prompt,72 if m=='single'else 140)
    if not raw:raise SystemExit('incomplete profile')
    x=dict(i=i,m=m,response=raw,receipt=c)
    save(dest,x);return x
 with ThreadPoolExecutor(4)as pool:res=list(pool.map(task,tasks(qs)))
 commit('shift-lock',dict(t=now(),seal=fingerprint(F/'seal.json'),attempts=commit('shift-attempts',res)))
if __name__=='__main__':run()
