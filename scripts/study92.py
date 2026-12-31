"""Score exported, unverified human records without network. Automated fixtures are not human data."""
import json,sys,math,statistics as stats
from collections import Counter
from pathlib import Path
from pins92 import load_csv,R
def need(test,error):
    if not test:raise ValueError(error)
def score(sessions,*,automated_check=False):
    data=load_csv((R/'docs/pins92.csv').read_text('utf8'))
    sets={(16,18),(19,43),(25,41),(20,24),(0,12)}
    seen=set();total=Counter();people=[];diff=[];clean=[];all_valid=[]
    for sess in sessions:
        who=sess['who']
        need(sess['schema']=='pin92-1' and sess['state'] in ['完成','中止','进行中'],'非本试验数据')
        need((who in ('TEST','UITEST92'))==automated_check,'自动测试代号不得作为人员记录')
        full=sess['state']=='完成'
        if full:
            need(who not in seen,'完成者代号重复');seen.add(who)
        rows=sess['entries'];plan=sess['orders']
        need(len(plan)==10 and (len(rows)==10 if full else len(rows)<10),'记录数不符')
        need({tuple(sorted((p['sheet'],q['sheet']))) for p,q in zip(plan[::2],plan[1::2])}==sets,'配对表号不符')
        for i,z in enumerate(plan):
            need(z['pair']==i//2+1 and z['mode'] in ['辅助','手工'] and (i==0 or (z['mode']!=plan[i-1]['mode'])==bool(i%2)),'顺序异常')
        total['完成人数' if full else '中止或未完成场次']+=1
        eligible=[]
        for i,r in enumerate(rows):
            need(all(r[k]==plan[i][k] for k in ('mode','sheet','pair')),'任务错配')
            sheet=r['sheet'];m=r['mode'];truth=data[4*sheet:4*sheet+4]
            action='隔离复测' if any(v['risk'] for v in truth) else '常规复核'
            prev=0;attempts=r['attempts'];need(len(attempts)>0,'无原始记录')
            for j,a in enumerate(attempts):
                need(math.isfinite(a['elapsed']) and a['elapsed']>prev,'计时顺序异常')
                prev=a['elapsed'];need(len(a['submitted'])==4,'测点数不符')
                mistakes=sum(v!=[t['source'][2],t['status']] for v,t in zip(a['submitted'],truth))
                missed=sum(t['marginNm']<=0 and v[1] in ('限内','') for v,t in zip(a['submitted'],truth))
                need(mistakes==a['errors'] and missed==a['missed'],'计分与原始数据不符')
                need((not mistakes and a['action']==action)==(j==len(attempts)-1),'缺少纠错或重复完成')
                if j==0:
                    total[m+'首答漏检点']+=missed
                    total[m+'首答处置错误单']+=a['action']!=action
            need(prev==r['seconds'] and abs(prev-attempts[0]['elapsed']-r['redo'])<1e-6,'时间差异')
            total[m+'已完成单']+=1;total[m+'纠错单']+=len(attempts)>1
            total[m+'切出单']+=bool(r['focusLoss'])
        if not full:continue
        for a,b in zip(rows[::2],rows[1::2]):
            delta=sum((1 if r['mode']=='手工' else -1)*r['seconds'] for r in (a,b))
            diff.append(delta)
            if any(r['focusLoss'] for r in (a,b)):continue
            all_valid.append(delta)
            if any(len(r['attempts'])!=1 for r in (a,b)):continue
            eligible.append(delta);clean.append(delta)
        people.append(dict(有效对数=len(eligible),首答均正确秒差中位数=median(eligible)))
    if automated_check:return {'automated':True,'pairs':len(diff),'eligible':len(clean)}
    return dict(说明='钢销操作可用性测试。手工减辅助的时间差包含免抄录的影响，无法单独衡量 AI 贡献或整单收益。身份与独立性须另验。',统计=total,
        含返工与切出秒差中位数=median(diff),含返工无切出秒差中位数=median(all_valid),首答均正确且无切出对数=len(clean),
        首答均正确且无切出秒差中位数=median(clean),分人统计=people)
def median(a):return round(stats.median(a),2) if a else None
if __name__=='__main__':
    if not sys.argv[1:]:raise SystemExit('python scripts/study92.py file1.json [file2.json ...]')
    print(json.dumps(score([x for p in sys.argv[1:] for x in json.loads(Path(p).read_bytes())]),ensure_ascii=False,indent=2))
