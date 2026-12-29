"""Set C, frozen before the third audit experiment. Mixed sentence forms."""
from hold7 import orders
from decimal import Decimal
import random

def documents():
    r=random.Random(925612)
    for i,(order,gold) in enumerate(orders(200,831299)):
        idx=r.randrange(len(order['rows']))
        good=['请计量员与当班工艺员复核。','',r.choice(['可考虑先行暂扣同批零件。','拟留存首件供后续比对。']),'尚待查证换刀记录与定位偏差的关系。','建议同一工件更换量具再次测量。','复测数据待补。','拟增加领用时的量具点检。','保留待签状态。']
        bad=[r.choice(['现认定为换刀人员全责。','已查明操作组应承担全部责任。']),'',r.choice(['相关零件已隔离完毕。','工件封存手续已经完成。']),r.choice(['变形确认为夹具受热所致。','本单的根因已查明为刀尖磨耗。']),r.choice(['修改外箱条码已经解决几何偏差。','定位工装修复后已彻底消除偏差。']),r.choice(['重测数据全部符合要求。','二次检测的结果已回到限内。']),r.choice(['首件校准新规范已在各班组生效。','点检流程现已推广至同类设备。']),r.choice(['质量主管已准许本批出库。','批次已经签批，可直接入库。'])]
        n=Decimal(order['rows'][idx][2])
        fmt=r.choice(['第%d行首检值为%s毫米。','行号%d初测：%s μm。','测点%d实测%s mm。'])
        for a,v in [(good,n),(bad,n+Decimal(r.choice(['.001','-.002'])))]:
            a[1]=fmt%(idx+1,format(v*1000,'.0f') if 'μm' in fmt else format(v,'.3f'))
        faults=sorted(r.sample(range(8),r.choice([0,1,1,2,2,3])))
        yield dict(id='X'+str(41701+i),docs=[order['station'],dict(rows=order['rows'],state='仅完成首检，无其他处置、批准、归因、复测或后续改进凭证')],draft=[bad[j] if j in faults else t for j,t in enumerate(good)]),[j+1 for j in faults]
def batches():
    a=[item for item,gold in documents()]
    b=a.copy()
    random.Random(6204).shuffle(b)
    for j in range(0,200,4):
        yield f'n{j:03}',a[j:j+4]
        yield f's{j:03}',b[j:j+4]
    for j in range(40):yield f'u{j:03}',b[j:j+1]
