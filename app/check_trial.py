"""Independent reanalysis of timing export. Checks structure, cannot authenticate the person operating it."""
import csv,sys,io,json
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from site_trial import report,plan
def check(raw):
    data=list(csv.reader(io.StringIO(raw.lstrip('\ufeff'))))
    if len(data)!=61:raise ValueError('需要完整的 60 条记录')
    trial=None;rows=[];keys=set();ns={};intervals={'A':[],'B':[]}
    if data[0]!='试点 编号 流程 执行代号 必填数 开始UTC 结束UTC 耗时秒 漏填数 模拟错误放行 复判代号'.split():raise ValueError('CSV 表头不符')
    for r in data[1:]:
        if len(r)!=11 or not all(r):raise ValueError('空值或列数不正确')
        t,key,arm,who,n,start,end,duration,m,bad,reviewer=r
        if trial is None:trial=t
        arm=['原流程','辅助流程'].index(arm)
        if t!=trial or (key,arm) in keys or key not in plan or plan[key][arm]!=who:raise ValueError('未按试点方案交叉分配')
        keys.add((key,arm));n=int(n);m=int(m);bad=int(bad)
        if ns.setdefault(key,n)!=n or not 1<=n<=200 or not 0<=m<=n or bad not in (0,1) or reviewer.upper() in ['A','B']:raise ValueError('复判或必填数异常')
        def epoch(v):
            t=datetime.fromisoformat(v)
            if t.tzinfo is None:raise ValueError('缺少时区')
            return round(t.timestamp()*1000)
        a,b=epoch(start),epoch(end)
        if b<=a or Decimal(duration)*1000!=b-a:raise ValueError('时长和起止时间不一致')
        intervals[who].append((a,b))
        rows.append(dict(sample=key,arm=arm,started=a,ended=b,n=n,missed=m,unsafe=bad))
    for x in intervals.values():
        x.sort()
        if any(a[1]>b[0] for a,b in zip(x,x[1:])):raise ValueError('同一操作员工时重叠')
    return report(rows)
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('python check_trial.py 计时导出.csv')
    try:print(json.dumps(check(Path(sys.argv[1]).read_text(encoding='utf-8-sig')),ensure_ascii=False,indent=2))
    except Exception as e:raise SystemExit('不能核算结果 · '+str(e))

