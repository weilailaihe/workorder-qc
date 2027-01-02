"""Authoring only. Does not run the candidate. Payload stays private until the prediction lock."""
from sealing import *
from factory import event,order,reference
from prompts import voice,reverse,faith
from material import lines
from random import Random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
P=H/'private/exam'
STYLES='检验计划附记 风险评审记录 过程变更核实 跨库盘点备注 返修链条确认记录 交付前抽核 质量周报节选 验证评审简记 夜间交接录音摘要 包装核查记录 到货工位答复 工单复核意见'.split()
def candidates(seed,b):
 rng=Random(seed+27211+b)
 cells=[(k,y)for k in range(4)for y in '齐缺查']*5;rng.shuffle(cells)
 return [event(k,y,seed+1000000+b*100+i,'rewrite')for i,(k,y) in enumerate(cells)]
def draft(pair):
 import meter
 seed,b=pair;dest=P/'batches'/f'{b}.json'
 if dest.exists():return
 subjects=candidates(seed,b)
 src=[[x['product'],x['fact']]for x in subjects]
 prompt=voice(src,STYLES[b%len(STYLES)])
 raw,rec=meter.run('seal23',prompt,3800,.65)
 if not raw:raise SystemExit('no completed request')
 par=lines(raw,len(src));proof=[[z[1],p]for z,p in zip(src,par)]
 rx,receipt=meter.run('seal23',reverse(proof),880)
 if not rx:raise SystemExit('no completed audit')
 approved=faith(rx,len(src))
 save(dest,dict(materials=par,approved=approved,records=[rec,receipt],raw=raw,checked=rx))
def build():
 import meter
 lock=verified();seed=lock['seed'];assert not(F/'seal.json').exists()
 meter.setup();rng=Random(seed);records=[];accepted=Counter();dispute=Counter();witness=[];evidence=[]
 training={t for k,t,y in get(H/'private/fitrows.json')}
 seen=training.copy()
 for old in [H/'first/proof',H/'second/proof']:
    seen.update(n['text'] for q in get(old/'questions.json') for n in q['notes'])
 for k in range(4):
    for y in '齐缺查':
        for i in range(200):
            a=event(k,y,seed+10000*k+1000*'齐缺查'.index(y)+i,'program')
            t=a['product']+'，'+a['fact']+'。'
            idx=i
            while t in seen:
                idx+=200
                assert idx<990
                a=event(k,y,seed+10000*k+1000*'齐缺查'.index(y)+idx,'program')
                t=a['product']+'，'+a['fact']+'。'
            seen.add(t)
            records.append((a,t))
 with ThreadPoolExecutor(9)as pool:
    bad=0
    for start in range(0,72,9):
        batches=list(range(start,start+9))
        if (P/'omit.json').exists():
            omit=get(P/'omit.json');batches=[i for i in batches if i not in omit]
        list(pool.map(draft,[(seed,b)for b in batches]))
        n=0
        for b in batches:
            x=get(P/'batches'/f'{b}.json')
            witness+=x['records']
            evidence.append(dict(b=b,raw=x['raw'],checked=x['checked']))
            for a,t,ok in zip(candidates(seed,b),x['materials'],x['approved']):
                label=(a['kind'],a['y'])
                if not t or not ok:dispute['formatOrMeaning']+=1;continue
                n+=1
                if t in seen:dispute['overlap']+=1;continue
                if accepted[label]>=200:dispute['extra']+=1;continue
                accepted[label]+=1;records.append((a,t));seen.add(t)
        bad=bad+1 if n<len(batches)*60*.95 else 0
        print('author',start,len(records),n,flush=True)
        if bad>=2:raise SystemExit('meaning validation alarm')
        if len(records)==4800:break
 assert len(accepted)==12 and min(accepted.values())==200 and len(records)==4800
 rng.shuffle(records)
 questions=[];answers=[]
 for j,(a,t)in enumerate(records):
    o=order(j,a,t);questions.append(o)
    answers.append(dict(**a,**reference(o)))
 x=commit('questions',questions);p=P/'answers.json';save(p,answers)
 z=commit('authoring',dict(receipts=witness,excluded=dispute,batches=evidence))
 commit('seal',dict(t=now(),freeze=fingerprint(F/'freeze.json'),questions=x,answers=fingerprint(p),authoring=z,n=len(questions)))
if __name__=='__main__':build()
