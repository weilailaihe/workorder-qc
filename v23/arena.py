"""Supplementary adversarial queue study. Reuses published tickets, never an independent blind trial."""
from pathlib import Path
from functools import lru_cache
from random import Random
import sys,hashlib,json,collections,statistics,math
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
from protocol import compact,get,RULES,SYSTEM,TASKS
@lru_cache(maxsize=1)
def inputs():
 q=get(H/'proof/questions.json')
 indices=list(range(len(q)));Random(570018).shuffle(indices)
 assert len(q)==4800
 return q,indices
def selected(o):
 return max((r for r in o['notes'] if all(r[k]==o[k] for k in ['lot','station','part','rev'])),key=lambda x:x['seq'])
def prepare(g,n,arm):
 q,indices=inputs()
 rng=Random(635791+g*154863+n)
 focus=indices[g*6:g*6+6]
 assert len(focus)==6 and n>=60 and arm in ['raw','sorted','exact','small','think']
 asks=[];docs=[];anchors=[]
 ids=rng.sample(range(110000,969999),n)
 for j,i in enumerate(focus):
    o=q[i];key=[o[k]for k in ('lot','station','part','rev')];r=selected(o)
    asks.append(key+[TASKS[o['kind']]])
    src='Q'+str(ids[len(docs)]);anchors.append(src)
    docs.append([src,*key,r['seq'],r['text']])
    for h in range(9):
       z=key.copy()
       if h<4:z[h]=[q[rng.randrange(len(q))]['lot'],rng.choice(['测长室','返修A','巡检站']),key[2]+'R',key[3]+'B'][h]
       record=rng.choice(q)['notes'];text=rng.choice(record)['text']
       if h==0 and z==key:z[0]+='B'
       docs.append(['Q'+str(ids[len(docs)]),*z,r['seq']-1-h if h>=4 else r['seq']+rng.randrange(2,32),text])
 for i in rng.sample([i for i in range(len(q))if i not in focus],n-len(docs)):
    o=q[i];r=selected(o)
    docs.append(['Q'+str(ids[len(docs)]),o['lot'],o['station'],o['part'],o['rev'],r['seq'],r['text']])
 rng.shuffle(docs)
 winning=[max([x for x in docs if x[1:5]==k[:4]],key=lambda x:x[5])for k in asks]
 assert [x[0]for x in winning]==anchors
 if arm=='sorted':docs.sort(key=lambda r:(r[1:5],-r[5]))
 if arm=='small':docs=[x for x in docs if any(x[1:5]==a[:4]for a in asks)]
 if arm=='exact':docs=winning
 instruction=SYSTEM+RULES+'核查6张工单。对每张工单先精确匹配批号、工位、件号、修订号，再从四项均一致的原件中按登记序最大取唯一最新原件，按该单所问主题判齐缺查。只输出与工单同序的JSON二维数组共6项，每项形如["Q123456","齐"]，第一项必须是原件编号。'
 if arm=='sorted':instruction+='凭证已按四项主键升序、登记序降序排列。在每张工单对应键完全匹配的组内，选择第一条。'
 text=instruction+compact([['批号','工位','件号','修订号','主题'],asks,['原件编号','批号','工位','件号','修订号','登记序','原文'],docs])+'请完成下列工单核对，只输出6组原件编号和结论。'+compact(asks)
 return text,focus,anchors,docs
def decode(raw):
 try:
    x=json.loads(raw.strip().strip(chr(96)).removeprefix('json').strip())
    return x if isinstance(x,list)and len(x)==6 and all(type(y)==list and len(y)==2 and isinstance(y[0],str)and y[1]in ('齐','缺','查') for y in x)else None
 except (ValueError,AttributeError):return None
if __name__=='__main__':
 for n in (192,1024,2048,2560,3000,3500):
    text,*_=prepare(0,n,'raw');print(n,len(text),len(text.encode()))
