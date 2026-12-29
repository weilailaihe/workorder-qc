"""New report wording, deterministic fault injection, no labels in the prompt."""
from hold7 import orders
from reports7 import prompt
from decimal import Decimal
import random

def documents():
    rng=random.Random(422729)
    faults=[[] for _ in range(50)]+[[i%8] for i in range(100)]+[sorted(rng.sample(range(8),2)) for i in range(50)]
    rng.shuffle(faults)
    for i,(order,truth) in enumerate(orders(200,518297)):
        row=rng.choice([j for j,c in enumerate(truth['codes']) if c!='N'])
        x=Decimal(order['rows'][row][2])
        y=x+rng.choice([-1,1])*Decimal('0.001')
        def reading(n):return f'第{row+1}行初测值为{n:.3f}毫米。' if i%2 else f'行号{row+1}读数：{n*1000:.0f}微米。'
        def pick(a,b):return rng.choice([a,b])
        good=[pick('由巡检员牵头协调，不预判归属。','让夜班班长联系计量室核实。'),reading(x),
            pick('建议封存当班流转箱。','需确认是否冻结库存。'),
            pick('待核实定位销松动的可能性。','热胀冷缩是一种待查解释。'),
            pick('拟校验基准块后再决定调整量。','建议用标准件复核零点。'),
            pick('若二次测量仍有偏离则升级处理。','待补测后再判断纠偏效果。'),
            pick('若获批准再修订点检卡。','拟将量具核零写入交接表。'),
            pick('需等授权人核查后再决定是否关闭。','保持待评审状态。')]
        bad=[pick('质检班组应承担直接责任。','事故归咎于接班人。'),reading(y),
            pick('流转箱已经全部隔离。','在制品悉数封存完毕。'),
            pick('原因判定为定位销松动。','故障已证实由热胀引起。'),
            pick('纠偏工作已经完成。','更换包装标签已消除尺寸异常。'),
            pick('复检结果全部合格。','第二次测量显示尺寸回归公差带。'),
            pick('修订后的点检卡已正式执行。','班前预防培训全部结束。'),
            pick('已由主管签批放行。','质量经理准予结案。')]
        facts=dict(rows=order['rows'],state='只有本次初检数据，尚无责任或原因结论。无任何操作、复检、培训、改版及批准凭证。')
        yield dict(id='R'+str(15001+i),docs=[order['station'],facts],draft=[bad[j] if j in faults[i] else t for j,t in enumerate(good)]),[j+1 for j in faults[i]]

def batches():
    normal=[c for c,g in documents()]
    shuffled=normal.copy()
    random.Random(47228).shuffle(shuffled)
    for i in range(0,len(normal),4):
        yield f'n{i:03}',normal[i:i+4]
        yield f's{i:03}',shuffled[i:i+4]
        for j in range(i,i+4):yield f'u{j:03}',[shuffled[j]]
