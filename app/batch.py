import csv,io,re
from decimal import Decimal
def inspect_csv(raw):
    rows=csv.reader(io.StringIO(raw.strip()),strict=True)
    if next(rows,None)!=['序号','下限mm','上限mm','实测mm']:raise ValueError('表头需与模板一致')
    ids=set();points=[];limits=None
    for row in rows:
        if not row:continue
        if len(row)!=4 or not re.fullmatch(r'[a-zA-Z0-9_-]{1,24}',row[0]) or row[0] in ids:raise ValueError('编号为空、重复或格式不正确')
        if not all(re.fullmatch(r'\d{1,6}(?:\.\d{1,6})?',v) for v in row[1:]):raise ValueError('仅接受非负毫米数，最多六位小数')
        ids.add(row[0])
        lo,hi,x=map(Decimal,row[1:])
        if lo>=hi or limits and limits!=(lo,hi):raise ValueError('每次仅处理同一对规格上下限')
        limits=(lo,hi)
        diff=max(lo-x,x-hi,Decimal(0))
        points.append(dict(id=row[0],value=str(x),delta=str(diff),status='超差' if diff else '边界' if x in limits else '区间内',height=float((x-lo)/(hi-lo))))
    if not 1<=len(points)<=500:raise ValueError('每次支持 1 至 500 个测点')
    bad=[p for p in points if p['status']=='超差']
    edge=[p for p in points if p['status']=='边界']
    return dict(points=points,lo=str(lo),hi=str(hi),count=len(points),bad=len(bad),edge=len(edge),worst=max(bad,key=lambda p:Decimal(p['delta'])) if bad else None)

