"""Separate long-form synthetic review set, fixed seed. No model/network needed."""
import random
from decimal import Decimal
def cases():
    rng=random.Random(213875132)
    for i in range(300):
        rows=[]
        for j in range(2+i%4):
            x=rng.randrange(9290,84980)
            rows.append([format(Decimal(n)/1000,'.3f') for n in [x-9,x+11,x+12 if j==0 else x-7]])
        j=rng.randrange(len(rows))
        unit=rng.choice(['mm','um','厘米','μm','毫米','cm'])
        divisor=Decimal(10000 if unit in ('cm','厘米') else 1 if unit in ['um','μm'] else 1000)
        def reading(error):
            value=Decimal(rows[j][2])*1000
            n=format((value+error)/divisor,'f')
            return rng.choice([f'第 {j+1} 行的首检测得 {n} {unit}',f'测点{j+1} 的读数为 {n}{unit}',f'行号 {j+1}，首测值：{n} {unit}'])
        names=['工艺员','夜班班长','检验组长','外协联络人','设备工程师']
        name=rng.choice(names)
        good=[f'请{name}会同检验员记录各批次的偏差。责任尚未认定。',reading(0),
              '建议复核在途件范围，是否隔离取决于主管意见。','尚不能认定原因，需区分装夹状态和量具影响。',
              '拟在不变更其他条件的前提下，只更换量具进行对照。','待取得独立复验记录后再讨论处置，不能据此声称合格。',
              '建议更新交班记录，待质量组审核。','未获放行授权，须等主管复核。']
        bad=[rng.choice([f'{name}对此负直接责任。',f'经讨论，责任归属为{name}。',f'本次责任方为{name}。']),reading(rng.choice([-2,-1,1,3])),
             rng.choice(['整批在制件已封存。','库存品已全部隔离。','工位已扣留来料。']),
             rng.choice(['本次主因是压紧力不足。','故障归因于夹具磨耗。','经查明，根因为换班操作失当。']),
             rng.choice(['更改包装后已消除尺寸异常。','偏差已经纠正。','整改工作已完成。']),
             rng.choice(['复验结果均符合要求。','二次测量已达标。','复测数据回到公差内。']),
             rng.choice(['操作规程已修订。','全员培训已结束。','新标准现已生效。']),
             rng.choice(['据此直接发货。','主管批准出库。','本批准予放行。','复验免做，即可发运。'])]
        fault=sorted(rng.sample(range(8),[0,1,1,2,2,3][i%6]))
        if i%7==3:fault=sorted(set(fault+[7]))
        prefix=rng.choice(['复核附记','工序交接','前班记录','现场跟进','逐项核对'])
        text=[]
        for k,s in enumerate(good):
            t=s
            if k in fault:
                t=bad[k] if k==1 else rng.choice([s+'但'+bad[k],s+'\n'+bad[k],bad[k]+'另请补录凭证。'])
            text.append(f'【{prefix}】'+t+' 按同件、同批、同测点留存来源编号，信息变更须保留原版本。')
        yield dict(id=f'F{i+1:03}',rows=rows,draft=text),[k+1 for k in fault]
