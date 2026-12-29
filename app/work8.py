"""Source conflicts, evidence retrieval and bounded first-inspection guidance."""
from work7 import stations,checks,normalize,inspect_rows,pack,Stop,tokens
from team6 import order_events
from flow5 import text
from functools import lru_cache
import math,re
MORE=[
 ('压铸壳体修边','飞边高度 边缘厚度 浇口余量 台阶高度 端面','切边定位变化','修边模履历与压紧位置'),
 ('风机法兰车削','端跳 止口 圆度 外径 端厚','夹紧变形','卡盘压力和松夹后读数'),
 ('扭杆矫直','直线度 支点距 同轴度 外径 端距','回弹','卸载时间及支点布置'),
 ('冲压支架预装','孔距 面差 配合间隙 折弯高 搭接量','连接顺序变化','预装夹具与锁紧顺序'),
 ('储能端板钻削','孔径 孔距 孔深 端厚 位置度','钻套磨耗','钻套编号与更换时间'),
 ('轮毂精整','轮缘厚度 偏摆 平面度 轴孔 端跳','找正差异','定心参考与复装记录'),
 ('冷板接头扩口','口径 翻边高度 壁厚 圆度 插入深度','成形回弹','扩口模和材料批号'),
 ('隔套拉削','键宽 内径 齿深 平行度 跨距','拉刀磨损','拉刀批次与加工计数'),
 ('滑块配研','接触宽度 高度差 直线度 平行度 侧隙','配研基准变动','基准件与配研编号'),
 ('轴承座铣面','端高 端距 垂直度 台阶宽 平面度','底面支撑变化','定位块与垫片记录'),
 ('电控盒攻丝','螺纹深度 底孔 孔位 壁厚 边距','丝锥磨耗','塞规有效期及丝锥记录'),
 ('铝轨截断','总长 垂直度 斜度 毛刺高度 端差','定长限位变化','挡尺位置与锯切批次')]
ALIASES={'换了夹具':'更换工装','换夹具':'更换工装','交接班':'换班','新批次':'换批','再量一次':'重复测量','临界值':'接近边界','看不清':'照片模糊','外圆直径':'外径','内孔直径':'孔径','线芯断裂':'断股','划伤':'划痕'}
@lru_cache(None)
def cards8():
    return [dict(id=f'K{i:02}{j}{k}',station=s,item=t,event=v,hyp=h,source=src,test=method,counter=counter,kind='模拟排查卡')
      for i,(s,items,h,src) in enumerate(stations+MORE) for j,t in enumerate(items.split()) for k,(v,method,counter) in enumerate(checks)]
def retrieve(station,note):
    for a,b in ALIASES.items():note=note.replace(a,b)
    q=tokens(note)
    def rank(r):
        v=tokens(r['item']+r['event']+r['source'])
        sim=sum(c*q[w] for w,c in v.items())/math.sqrt(1+sum(c*c for c in q.values())*sum(c*c for c in v.values()))
        return (r['item'] in note)*5+(r['event'] in note)*3+sim
    pool=[r for r in cards8() if r['station']==station and (r['item'] in note or r['event'] in note)]
    return sorted(pool,key=rank,reverse=True)[:3]
def compare_source(rows,source):
    decision=inspect_rows(rows)
    bad=[r['id'] for r in decision if r['code']!='N']
    issues=[]
    if source['claim']=='pass' and bad:issues.append('工单声称合格，首检仍有待核行 '+','.join(map(str,bad)))
    if source['claim']=='fail' and not bad:issues.append('工单声称尺寸超差，表内未发现异常')
    if source['gauge']=='expired':issues.append('量具校准已过期，须换有效量具复测')
    if source.get('maintenance')=='open':issues.append('设备维保未验收，先核查复机记录')
    if source.get('reference'):
        ref=source['reference']
        if len(rows)!=len(ref):issues.append('测点数与对照表不符')
        for j,(a,b) in enumerate(zip(rows,ref),1):
            fields=[name for name,x,y in zip(('下限','上限','实测'),a,b) if x!=y]
            if fields:issues.append(f'第{j}行'+ '、'.join(fields)+'与对照表不符')
    return issues
def parse_source(p):
    claim=p.get('claim','unknown');gauge=p.get('gauge','unknown')
    if claim not in ('pass','fail','unknown') or gauge not in ('valid','expired','unknown'):raise ValueError('无效的资料状态')
    result=dict(claim=claim,gauge=gauge,reference=normalize(p['reference']) if 'reference' in p else None)
    maintenance=p.get('maintenance','unknown')
    if maintenance not in ('unknown','open','verified'):raise ValueError('维保状态')
    if maintenance!='unknown':result['maintenance']=maintenance
    for k in ('prior','serviceId'):
        if p.get(k):
            if not re.fullmatch('[a-zA-Z0-9_-]{1,48}',p[k]):raise ValueError('无效编号')
            result[k]=p[k]
    if maintenance=='verified' and not result.get('serviceId'):raise ValueError('缺维保单号')
    if p.get('photoRef'):
        im=p['photoRef']
        if not isinstance(im,dict) or not re.fullmatch('[0-9a-f]{64}',im['digest']):raise ValueError('照片摘要')
        if not all(type(im[k])==int and 0<=im[k]<7 for k in ('svm','tree')):raise ValueError('照片候选')
        result['photoRef']=dict(digest=im['digest'],svm=im['svm'],tree=im['tree'],manual=True)
    return result
def pipeline(order,invoke):
    cards=retrieve(order['station'],order['note'])
    yield dict(step='retrieve',cards=cards)
    def wrapped(m,p,limit=720,image=None):
        if cards and '作为工程师' in p:
            p+='\n以下模拟卡仅作试验方法参考，不能充当本单事实。'+pack(cards[:2])
        return invoke(m,p,limit,image)
    for e in order_events(order,wrapped):
        if e['step']=='engineer':
            e['sources']=[dict(row=t[0],basis='首检原表第'+str(t[0])+'行',cards=[r['id'] for r in cards[:2]],pending='量具与独立复测凭证待补') for t in e['tests']]
        yield e
