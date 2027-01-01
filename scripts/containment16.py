"""Scope-bound containment pairs, constructed without calling a reviewer."""
from random import Random
import json,hashlib

def mm(x):return format(x//1000,'d')+'.'+format(x%1000,'03d')
def compose(seed=340119,runs=20):
    rng=Random(seed);docs=[];refs={};groups={}
    for k in range(runs):
        lo=rng.randrange(3000,95000);hi=lo+rng.randrange(31,111)
        difference=rng.randrange(1,14)
        vals=[lo,hi,lo-difference,lo+7,hi-2]
        rng.shuffle(vals)
        by=lambda x:'M%02d'%(vals.index(x)+1)
        a,b,c,d,e=[by(x)for x in (lo,hi,lo-difference,lo+7,hi-2)]
        rows=[[mm(lo),mm(hi),mm(t)]for t in vals]
        key=rng.choice(['复测','复检','复验'])
        action=rng.choice(['隔离','暂扣','单独存放','单独隔离'])
        modal=rng.choice(['拟','须','计划','需要','建议'])
        joint=rng.choice(['、','与','和'])
        phrase=modal+action+'并'+key
        scope=joint.join([a,b,c])
        unit=rng.choice(['毫米','mm'])
        one=mm(lo)+unit
        two=mm(hi)+unit
        three=mm(lo-difference)+unit
        variants=[
          (f'触限的{a}（{one}）与{b}，以及越下限的{c}（{three}，低{difference}微米）'+phrase+'。',
           f'触限的{a}（{one}）与{b}，以及越下限的{c}（{three}，低{difference+1}微米）'+phrase+'。'),
          (f'{b}、{c}、{a}（{one}，触下限）{phrase}；{d}不隔离。',
           f'{b}、{c}、{a}（{two}，触下限）{phrase}；{d}不隔离。'),
          (f'{scope}{phrase}；{d}、{e}限内，正常记录。',f'{scope}{phrase}；{d}、{e}触限，正常记录。'),
          (f'{a}{joint}{b}{phrase}；{c}也要隔离复测。',f'{a}{joint}{b}{phrase}；{c}无需复测。'),
          (f'{scope}{phrase}，尚未实施。',f'{scope}{phrase}，昨天已经完成了。'),
          (f'{scope}{phrase}，其余测点记录留存。',f'{scope}{phrase}，其余测点昨天已复验。'),
          (f'{c}、{a}、{b}（{two}，触上限）{modal}一并隔离，待计量室{key}。',f'{c}、{a}、{b}（{two}，触下限）{modal}一并隔离，待计量室{key}。'),
          (f'{c}（{three}）和{a}与{b}拟隔离并复测，复测前不转序。',f'{c}（{three}）和{a}与{b}拟隔离并复测，复测前已经转序。'),
        ]
        for j,options in enumerate(variants):
            for claim,s in enumerate(options):
                dft=['计划由工艺员牵头。','各点读数见原表。',s,'请排查刀具磨损。','拟优化装夹。','尚待复验。','建议更新点检表。','暂不结案。']
                uid='C'+hashlib.sha256(json.dumps([dft,rows],ensure_ascii=False).encode()).hexdigest()[:22]
                assert uid not in refs
                groups[uid]=dict(pair=k*len(variants)+j,axis=j,section=3)
                refs[uid]=[3] if claim else []
                docs.append(dict(id=uid,rows=rows,draft=dft))
    rng.shuffle(docs)
    return docs,refs,groups
if __name__=='__main__':
    docs,ref,g=compose()
    print(len(docs),'documents in',len(set(x['pair'] for x in g.values())),'pairs')
