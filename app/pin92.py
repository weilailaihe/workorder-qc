"""Exact fixed point for standalone inch imports, never converted to rounded mm rows."""
import re,csv,io
from proof91 import risk
def nm(v):
    if not isinstance(v,str) or not re.fullmatch(r'\d{1,3}(?:\.\d{1,4})?',v):raise ValueError('英寸值最多四位小数')
    i,_,f=v.partition('.')
    n=(int(i)*10000+int(f.ljust(4,'0')))*2540
    if n<=0:raise ValueError('尺寸须为正')
    return n
def inspect(rows,band=2):
    if type(band)!=int or not 1<=band<=100:raise ValueError('预警带 1 至 100 μm')
    if type(rows)!=list or not 1<=len(rows)<=2000:raise ValueError('行数超限')
    out=[]
    for row in rows:
        lo,hi,x=map(nm,row)
        if lo>=hi:raise ValueError('上下限无效')
        d=min(x-lo,hi-x)
        out.append(dict(measuredNm=x,marginNm=d,status='越限' if d<0 else '触限' if not d else '限内',risk=d<=band*1000))
    return out
def load_csv(s,band=2):
    if len(s)>180000:raise ValueError('文件过大')
    lines=list(csv.reader(io.StringIO(s.lstrip('\ufeff')),strict=True))
    if not lines or lines[0]!=['point','min_in','max_in','act_in']:raise ValueError('需要 point,min_in,max_in,act_in 英寸表')
    ids=[];rows=[]
    for point,*row in lines[1:]:
        if not re.fullmatch('[A-Za-z0-9_.-]{1,35}',point) or point in ids:raise ValueError('测点编号无效或重复')
        ids.append(point);rows.append(row)
    return [dict(point=p,source=r,**item) for p,r,item in zip(ids,rows,inspect(rows,band))]

