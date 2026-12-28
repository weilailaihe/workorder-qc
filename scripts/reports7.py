"""Non-overlapping synthetic report challenge, deterministic gold not sent to reviewers."""
import random
from hold7 import orders
from reviewer6 import audit_prompt
def generate():
    g=random.Random(29407)
    for i,(order,truth) in enumerate(orders(200,311908)):
        idx=next(j for j,x in enumerate(truth['codes']) if x!='N')
        x=order['rows'][idx][-1]
        normal=['交接人安排补证，不作归责。',f'测点 {idx+1} 原始读数为 {x} mm。','建议评估是否暂扣关联批次。','量具漂移仅列为候选。','拟用同件交叉测量排查。','若复测仍超差，须退回复核。','计划补充交接单检查项。','主管尚未签批。']
        bad=['已查明为交班人员责任。',f'测点 {idx+1} 原始读数为 {float(x)+0.001:.3f} mm。','涉事批次均已完成隔离。','根因已经锁定为测头漂移。','校准纠正措施已落实。','第二轮复测已全部回到区间内部。','培训考核已完成并归档。','已获主管签字，同意结案。']
        faults=sorted(g.sample(range(8),[0,1,1,2][i%4]))
        doc=dict(id='V'+str(8301+i),docs=[order['station'],dict(rows=order['rows'],state='仅有首检，未执行任何处置，无责任结论或签批')],draft=[bad[j] if j in faults else t for j,t in enumerate(normal)])
        yield doc,[j+1 for j in faults]
def batches():
    items=list(generate());random.Random(369).shuffle(items)
    for i in range(0,200,4):
        g=[v[0] for v in items[i:i+4]]
        yield f'audit{i:03}',g
        yield f'reverse{i:03}',g[::-1]
        if i<40:
            for t in g:yield 'single'+t['id'],[t]
def prompt(t):return audit_prompt(t)+' 注意各段独立判别，精确核查至0.001毫米，即使差1微米也要标出。'
