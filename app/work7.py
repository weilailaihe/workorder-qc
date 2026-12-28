"""Deterministic dimension handling and fictional investigation cards."""
from decimal import Decimal
import re,math,collections,functools
from team6 import order_events,inspect_rows,pack,Stop

stations=[
('轴套精车','外径 圆度 台阶长度 倒角 内径','换刀补偿','刀具与换刀日志'),
('阀体铰孔','孔径 锥度 孔深 孔距 同轴度','装夹偏移','夹具定位记录'),
('新能源母排','孔距 搭接宽度 折弯高度 平面度 镀层厚度','模具定位','冲压与折弯工序卡'),
('电池托盘','焊缝宽度 轮廓度 密封槽深度 底板厚度 对角线','热变形','焊接顺序与测温记录'),
('钣金冲压','翻边高度 冲孔孔径 切口宽度 折弯角间距 开口尺寸','回弹','卷料批次与模次'),
('冷轧钢板','板厚 浅坑 划痕 夹杂 凹痕','表面或成像干扰','原图照明和卷号'),
('线束压接','断股 剥线长 压接高度 端子宽度 拉出线股','压接位置变化','端子批号与剥线照片'),
('密封装配','压缩量 间隙 平面度 槽宽 搭接长度','配合位置偏移','配对件与装配顺序'),
('齿轮磨削','齿厚 齿距 径向跳动 齿宽 端面','砂轮状态变化','修整履历与测量基准'),
('泵盖镗削','止口 孔深 轴承座 孔距 密封面','基准变化','基准面与偏置日志'),
('电机定子','槽宽 槽深 内圆 叠厚 同心度','压装过程差异','压装曲线与叠片批号'),
('机器人减速器','齿隙 销径 垫片厚度 定位孔 轴向间隙','选配差异','配组号与垫片清单')]
checks=[
('换批','同一量具交叉复核前后批留样','若前后批差异消失，优先复核抽样方法'),
('换班','同件盲测并对齐两班交接记录','若两班结果一致，换班本身不足以解释偏差'),
('更换工装','按定位基准分组比较更换前后留样','若更换前已出现，核查更早工序'),
('重复测量','保留首测，换人换量具比对同一位置','若差异跟随仪器，先查量测系统'),
('接近边界','核对校准有效期、分辨力和不确定度','若区间跨限，停止归档并申请复核'),
('照片模糊','同一部位变换光照并带标尺复拍','若疑点随光源移动，排除反光后再判断')]
@functools.lru_cache(None)
def cards():
    return [dict(id=f'K{i:02}{j}{k}',station=s,item=item,event=v,hyp=h,source=src,test=t,counter=c,kind='模拟排查卡')
      for i,(s,items,h,src) in enumerate(stations) for j,item in enumerate(items.split()) for k,(v,t,c) in enumerate(checks)]
def tokens(text):
    text=re.sub(r'\s+','',text)
    return collections.Counter(text[i:i+2] for i in range(len(text)-1))
def search(query):
    q=tokens(query)
    def score(r):
        v=tokens(r['station']+r['item']+r['event']+r['source']+r['hyp'])
        overlap=sum((v&q).values())
        return sum(2 for k in ['station','item','event'] if r[k] in query)+overlap/math.sqrt(sum(x*x for x in v.values())*sum(x*x for x in q.values())+1)
    return [r for r in sorted(cards(),key=score,reverse=True)[:3] if score(r)>0]
def convert(value,unit):
    if unit not in ('mm','μm','um','cm') or not isinstance(value,str) or not re.fullmatch(r'\d{1,9}(\.\d{1,6})?',value):raise ValueError('单位或数值无效')
    a=Decimal(value)*{'mm':1000,'μm':1,'um':1,'cm':10000}[unit]
    if not 0<a<10000000 or a!=int(a):raise ValueError('仅接受整微米精度')
    return int(a)
def normalize(rows):
    if type(rows)!=list or not 1<=len(rows)<=12:raise ValueError('1至12行')
    out=[]
    for r in rows:
        if type(r)!=list or len(r)!=4:raise ValueError('缺列')
        a,b,x=[convert(v,r[3]) for v in r[:3]]
        if a>=b:raise ValueError('上下限顺序')
        out.append([f'{v/1000:.3f}' for v in (a,b,x)])
    if len(set(map(tuple,out)))<len(out):raise ValueError('重复测点请人工确认')
    return out
def pipeline(order,invoke,with_refs=True):
    matches=search(order['station']+' '+order['note']) if with_refs else []
    yield dict(step='retrieve',cards=matches)
    def wrapped(m,prompt,limit=720,image=None):
        if matches and '作为工程师' in prompt:
            prompt+='\n模拟参考卡，不能充当本单事实。仅取相关的对照方法。'+pack(matches[:2])
        return invoke(m,prompt,limit,image)
    yield from order_events(order,wrapped)
