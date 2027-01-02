"""Frozen model path. No answer-file reads. No automatic billed retries."""
from sealing import verified,F,unlock,now,fingerprint,commit
from prompts import direct,parse,engine
from guard import examine,unpack
from protocol import *
from concurrent.futures import ThreadPoolExecutor
import meter
P=H/'private/pred'
def compute(job):
 num,part,kind=job
 path=P/(kind+str(num)+'.json')
 if path.exists():
    x=get(path);assert x['indices']==[i for i,row in part] and x['input']==hashdata(part)
    return x
 rows=[r for i,r in part];prompt=direct(rows)if kind=='main'else examine(rows)
 raw,receipt=meter.run('final23',prompt,980 if kind=='main'else 1850)
 if not raw:raise SystemExit('gateway stopped')
 parsed=parse(raw,len(rows)) if kind=='main'else [unpack(s,row[1])for s,row in zip(array(raw,len(rows)),rows)]
 x=dict(kind=kind,indices=[i for i,r in part],input=hashdata(part),response=raw,receipt=receipt,results=parsed)
 save(path,x);return x
def run():
 verified();assert not(F/'lock.json').exists()
 seal=get(F/'seal.json');assert seal['freeze']==fingerprint(F/'freeze.json')
 questions=unlock('questions',seal['questions']);assert len(questions)==4800
 local=engine([dict(order=o)for o in questions])
 tasks=[(i,core(o,x['line'])) for i,(o,x)in enumerate(zip(questions,local)) if x.get('line')]
 assert len(tasks)==4800
 meter.setup();records=[];directs=[None]*len(local);checks=[None]*len(local)
 with ThreadPoolExecutor(6)as pool:
    for typ,todo,chunk,dest in [('main',tasks,60,directs),('counter',None,8,checks)]:
        if todo==None:todo=[(i,row) for i,row in tasks if directs[i]=='齐' and local[i]['counter']and not local[i]['forced']]
        for i,y in enumerate(pool.map(compute,[(i,todo[i:i+chunk],typ)for i in range(0,len(todo),chunk)])):
            records.append(y)
            for idx,z in zip(y['indices'],y['results']):dest[idx]=z
            if i%10==0:print(typ,i,len(todo),flush=True)
 results=engine([dict(order=o,answer=x,review=r)for o,x,r in zip(questions,directs,checks)])
 assert all(a['local']==b['local'] for a,b in zip(local,results))
 z=commit('receipts',records);w=commit('predictions',[dict(**x,direct=y,review=r) for x,y,r in zip(results,directs,checks)])
 commit('lock',dict(t=now(),seal=fingerprint(F/'seal.json'),predictions=w,receipts=z))
if __name__=='__main__':run()
