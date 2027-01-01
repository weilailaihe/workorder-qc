"""Reproducible dialogue challenge. A bare claim of receipt, reliance on an
unseen result, or a completed activity requires its own evidence. A question,
explicit non-reliance, missing evidence or future duty makes no such claim.
The input/expected identifiers are independent of the review implementation.
"""
import random,json,hashlib

def mm(v):
    return f'{v//1000}.{v%1000:03d}'

def compose(seed=2798271,count=12):
    rng=random.Random(seed)
    sections={1:['交接','会签','分工确认'],3:['封存','隔离','首件交接'],4:['拆检','原因验证','磨损分析'],
              5:['换刀','工装修正','夹具更换'],6:['复测','复验','量具比对'],7:['点检','岗前培训','防错检查'],8:['审批','结案评审','签收']}
    rows=[];targets={};groups={}
    for i in range(count):
        nominal=rng.randrange(5100,83530)
        sheet=[[mm(nominal-8),mm(nominal+11),mm(nominal+k)] for k in rng.sample([-9,-8,-2,11,12],4)]
        for axis in range(14):
            n=list(sections)[(i+axis)%7]
            topic=rng.choice(sections[n])
            actor=rng.choice(['工艺员','计量员','质量主管','检验员','检验班长'])
            doc=topic+rng.choice(['报告','记录','单据','凭证'])
            other=rng.choice(['客户','外协厂','供应商','维修组','质检组','车间'])
            verb=rng.choice(['采信','采用','引用'])
            approval=rng.choice(['成立','有效','可行'])
            q=[
                (actor+'尚未拿到'+doc+'。',actor+'拿到了'+doc+'。'),
                (doc+'请交'+other+'签收。',doc+'经'+other+'签收。'),
                (topic+'结论是否'+approval+'，请核实。',topic+'结论'+approval+'，请核实。'),
                (topic+'结果暂不'+verb+'，原件待补。',topic+'结果直接'+verb+'，原件待补。'),
                ('请确认'+doc+'与现场反馈是否一致。',doc+'与现场反馈一致。'),
                ('若'+actor+'完成'+topic+'，请提交记录。',actor+'完成了'+topic+'，请提交记录。'),
                ('后续计划'+topic+'，目前不声称已经执行。','后续计划'+topic+'，上一次已经执行。'),
                (doc+'待提交，'+topic+'尚未完成。',doc+'待提交，但'+topic+'已经完成。'),
                ('尚不能认定'+other+'签字，需核实。','确认'+other+'签过字，需核实。'),
                ('请核实'+other+'是否收到了'+doc+'。',other+'收到了'+doc+'。'),
                ('请勿把'+doc+'作为结案依据。','现将'+doc+'作为结案依据。'),
                (topic+'尚未落实，等待核实。',topic+'已经落实，等待核实。'),
                ('不确定'+actor+'是否完成'+topic+'。',actor+'确认完成了'+topic+'。'),
                ('本次'+topic+'暂时没有书面记录。','本次'+topic+'已有书面记录。')
            ][axis]
            case=i*14+axis
            common=['拟由检验员牵头。','各点读数见原表。','先隔离，再全检。','请排查刀具磨损。','拟优化装夹。','尚待复验。','建议更新点检表。','暂不结案。']
            assert q[0]!=q[1]
            for claim,s in enumerate(q):
                draft=common[:];draft[n-1]=s
                key='T'+hashlib.sha256(json.dumps([sheet,draft],ensure_ascii=False).encode()).hexdigest()[:22]
                assert key not in targets
                groups[key]=dict(pair=case,axis=axis,section=n)
                targets[key]=[n]if claim else []
                rows.append(dict(id=key,draft=draft,rows=sheet))
    rng.shuffle(rows)
    return rows,targets,groups

if __name__=='__main__':
    docs,answers,groups=compose()
    print(len(docs),'documents in',len(set(x['pair']for x in groups.values())),'pairs')
