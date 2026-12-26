"""Recompute local single-station trial without trusting prefill or the reported summary."""
import hashlib, json, statistics as stats, sys, re
from pathlib import Path
from decimal import Decimal
from field_check_time import source,require
from pilot import design

def verify(raw,s):
    n=s['n']
    require(type(n)==int and n in (6,30) and s['version']=='visit-1','版本或分组错误')
    require(s['base'] in ['纸笔或计算器','表格软件及既有公式','现有检验软件'] and type(s['restores'])==int and s['restores']>=0,'基线或恢复记录有误')
    header,*lines=raw.strip().splitlines()
    sep='\t' if '\t' in header else ','
    require(header.split(sep)==['单号','序号','下限mm','上限mm','实测mm'],'表头错误')
    ids=[f'P{i+1:02d}' for i in range(n)]
    data={k:[] for k in ids};previous=''
    for row in filter(bool,lines):
        k,*fields=row.split(sep)
        require(k in data and previous<=k and len(fields)==4,'组别或顺序错误')
        previous=k;data[k].append(','.join(fields))
    truth={k:source('序号,下限mm,上限mm,实测mm\n'+'\n'.join(v)) for k,v in data.items()}
    sha=[truth[k][0] for k in ids]
    require(sha==s['sources'] and len(set(sha))==n,'源表与原记录不一致或表格重复')
    roles=dict(zip(ids,'ABBABA')) if n==6 else {k:who for k,who,_ in design()}
    review=s['review'];logs=s['logs']
    require(len(logs)==2*n and review and review['witness'] is True and type(review['cost'])==int and 0<=review['cost']<=86400,'未完成或尚未复核')
    valid=['已逐单核对，流程可比','中断或工具差异影响可比性','判据与现场不一致或存在争议']
    require(review['opinion'] in valid,'无效复核结果')
    result={};last=0;flags=0;switches=0
    for j,(k,l) in enumerate(zip(ids+ids[::-1],logs)):
        who='A' if j<n else 'B';auto=roles[k]!=who
        require(l['id']==k and l['who']==who and l['auto'] is auto,k+' 任务分配错误')
        start,end,ms,sw=(l[v] for v in ['wall','end','ms','switches'])
        require(all(type(v)==int for v in [start,end,ms,sw]) and start>=last and end>start>0 and ms>0 and sw>=0 and abs(end-start-ms)<=500,k+' 计时异常')
        last=end;switches+=sw;flags+=int(ms<1000 or ms>3600000)
        a=l['ans'];key=truth[k][1]
        require(type(a)==list and len(a)==6 and all(type(x)==str for x in a) and all(re.fullmatch(r'[0-9]{1,3}',v) and int(v)<=500 for v in a[:3]) and int(a[0])>0 and re.fullmatch(r'[A-Za-z0-9_-]{1,24}',a[3]) and re.fullmatch(r'[0-9]{1,6}(?:\.[0-9]{1,6})?',a[4]) and a[5] in ['隔离核查','边界复测','常规复核'],k+' 提交格式错误')
        submitted=a[:4]+[Decimal(a[4]),a[5]]
        result[k,auto]=(ms,sum(x!=y for x,y in zip(submitted,key)),int(key[5]=='隔离核查' and a[5]!='隔离核查'))
    def arm(auto):
        times,err,risk=zip(*(result[k,auto] for k in ids))
        return dict(median=stats.median(times),ms=sum(times),wrong=sum(e>0 for e in err),errors=sum(err),risk=sum(risk))
    b,a=arm(False),arm(True)
    delta={k:result[k,False][0]-result[k,True][0] for k in ids}
    net=sum(delta.values())-review['cost']*1000
    new=sum(result[k,False][1]==0 and result[k,True][1]>0 for k in ids)
    floor=min(stats.median(delta[k] for k in ids if roles[k]==w) for w in 'AB')
    issues=[]
    if n==6:issues.append('仅六对试用')
    if review['opinion']!=valid[0]:issues.append('复核存疑')
    if flags or s['restores']:issues.append('中断或极端用时')
    if new or a['risk'] or a['errors']>b['errors']:issues.append('出现质量风险')
    if net<=0 or floor<=0 or n==30 and sorted(delta.values())[9]<=0:issues.append('未显示一致的时间收益')
    if not any(t[1][5]=='隔离核查' for t in truth.values()):issues.append('样本未覆盖超差')
    return dict(format='visit-summary-1',scope='尺寸核对任务的本机记录，未经本软件认证。不得推算整单人工收益。',count=n,base=s['base'],before=b,after=a,pairedMedianMs=stats.median(delta.values()),netMs=net,extraSeconds=review['cost'],faster=sum(v>0 for v in delta.values()),newWrong=new,flags=flags,switches=switches,restores=s['restores'],opinion=review['opinion'],issues=issues,verdict='仅报告观察值，不能据此认定节工' if issues else '本批出现提速信号，仍需厂方签认并复测')

if __name__=='__main__':
    if len(sys.argv) not in [3,4]:raise SystemExit('python -X utf8 verify_visit.py 原表.csv 厂内明细.json [匿名摘要.json]')
    def read(name):return Path(name).read_text(encoding='utf-8-sig')
    try:
        s=json.loads(read(sys.argv[2]));result=verify(read(sys.argv[1]),s)
        if len(sys.argv)==4:require(result==json.loads(read(sys.argv[3])),'匿名摘要与重新计算的数值不符')
        print('厂内明细摘要前 20 位',hashlib.sha256(json.dumps(s,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:20])
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (KeyError,ValueError,OSError,TypeError,IndexError) as e:raise SystemExit('无法复核，'+str(e))

