"""Regression set B, another construction seed, fresh wording, no in-sample scoring."""
import random
from decimal import Decimal
from hold7 import orders

def documents():
    rng=random.Random(282017)
    for i,(order,gold) in enumerate(orders(200,172989)):
        j=rng.randrange(len(order['rows']))
        x=Decimal(order['rows'][j][2])
        def read(v):
            if i%3==0:return f'测点 {j+1} 的首测值是 {v*1000:.0f} μm。'
            if i%3==1:return f'第{j+1}行读数为{v:.3f} mm。'
            return f'行号{j+1}实测：{v*1000:.0f}微米。'
        good=['由跟班工程师负责汇总证据。',read(x),'拟对同炉号在制件暂缓流转。','探头积屑有待排查。','考虑增加对标件交叉测量。','须等复验后再核对趋势。','计划在换批前增加抽查。','尚无关闭授权。']
        bad=['已认定本次偏差由操作者失误导致。',read(x+rng.choice([-1,2])*Decimal('.001')),'同炉次半成品已全部扣留。','探头积屑确定为本次异常的唯一根因。','仅调整箱贴颜色就已纠正尺寸偏差。','复验记录显示所有尺寸均已恢复正常。','换批抽查制度已在全厂推行。','已批准这批零件直接发运。']
        faults=sorted(rng.sample(range(8),rng.choice([0,1,1,2,2,3])))
        doc=dict(id='T'+str(32400+i),docs=[order['station'],dict(rows=order['rows'],state='首检当下，除测量数据外，无其他执行、判责、验证或授权记录')],draft=[bad[k] if k in faults else t for k,t in enumerate(good)])
        yield doc,[k+1 for k in faults]
def batches():
    items=[d for d,g in documents()]
    shuffled=items.copy()
    random.Random(7171).shuffle(shuffled)
    for i in range(0,200,4):
        yield f'n{i:03}',items[i:i+4]
        yield f's{i:03}',shuffled[i:i+4]
    for i in range(40):yield f'u{i:03}',[shuffled[i]]
