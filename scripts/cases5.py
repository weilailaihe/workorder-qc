"""Freshly authored scenario text for live integration runs. No model answers."""
import random
def scenarios():
    items=[
      ('精车','轴套换班后尺寸偏移，同批有两件偏小，缺第二把量具的读数','千分尺零位检查表缺一项'),
      ('折弯','加强板转角出现短线，打光方向改变后变暗，未核实是反光还是裂纹','卷料调整发生在前一班'),
      ('喷粉','托架表面高温后有成片小鼓包，没有对应的清洗液浓度记录','炉温日志需要重新导出'),
      ('钻孔','法兰背孔能勾住棉纱，出口有毛边，未核验刀尖磨损','钻头履历录入滞后'),
      ('焊接','焊道成像出现散布圆点，第二角度底片待补，保护气压力波动待查','未找到更换气瓶的时间'),
      ('装配','压力保持过程中盖板边缘有液迹，试验台自身泄漏还没排除','密封垫来料批次切换')]
    for i in range(48):
        j=i%6;name,fact,gap=items[j]
        note=f'批次 W{7100+i}。'+fact+'。'+[gap,'抽查记录未签字','夜班首次出现','返工后原因仍待查','同机台另一产品未复测','现场未提供检测工具校准单','相邻工位暂未见同样问题','批次追溯表缺一页'][i//6]
        if j==0:
            n=18000+random.Random(76291+i).randint(0,4000)
            yield dict(station=name,note=note,mode='manual',lo=f'{n/1000:.3f}',hi=f'{(n+40)/1000:.3f}',value=f'{(n-1-i%5)/1000:.3f}')
        else:yield dict(station=name,note=note,mode='incident')
