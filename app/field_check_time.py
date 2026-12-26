"""Check two offline browser logs against 30 local source files. No network."""
import hashlib,json,re,statistics as st,sys
from pathlib import Path
from decimal import Decimal
from batch import inspect_csv
from pilot import design

def require(condition,msg):
    if not condition: raise ValueError(msg)

def source(raw):
    data=inspect_csv(raw)
    def unit(x):return int(Decimal(x)*1000000)
    canon='\n'.join(f"{p['id']},{unit(data['lo'])},{unit(data['hi'])},{unit(p['value'])}" for p in data['points'])
    w=data['worst']
    expected=[str(data[k]) for k in ('count','bad','edge')]+[w['id'] if w else '-',Decimal(w['delta']) if w else Decimal(0),'隔离核查' if w else '边界复测' if data['edge'] else '常规复核']
    return hashlib.sha256(canon.encode()).hexdigest(),expected

def audit(folder,logs):
    plan=design()
    require(len(logs)==2 and {a['who'] for a in logs}=={'A','B'},'需两名不同操作者 A、B')
    run=logs[0]['run']
    require(re.fullmatch('[A-Za-z0-9_-]{2,24}',run) and all(a['run']==run and a['version']==1 for a in logs),'试点代号或版本不一致')
    truth={i:source((Path(folder)/(i+'.csv')).read_text(encoding='utf-8-sig')) for i,_,_ in plan}
    require(len({x[0] for x in truth.values()})==30,'源表重复')
    results={}; flags=[]
    for log in logs:
        who=log['who'];prev=0
        require(len(log['records'])==30,'必须完成 30 份，不能删除慢单或错单')
        for row,(i,manual,_) in zip(log['records'],plan if who=='A' else plan[::-1]):
            digest,expected=truth[i];auto=manual!=who
            require(row['id']==i and row['auto'] is auto and row['sha']==digest,i+' 顺序、分组或源表不一致')
            start,end,ms,blur=(row[k] for k in ['wall','end','ms','blur'])
            require(all(type(v)==int for v in (start,end,ms,blur)) and 0<start<end and start>=prev and ms>0 and blur>=0 and abs(end-start-ms)<=250,i+' 计时异常')
            prev=end
            if blur or ms<1000 or ms>3600000:flags.append(who+'-'+i)
            a=row['ans']
            require(isinstance(a,list) and len(a)==6 and all(type(v)==str for v in a) and all(re.fullmatch(r'\d{1,3}',v) and int(v)<=500 for v in a[:3]) and int(a[0])>0 and re.fullmatch('[A-Za-z0-9_-]{1,24}',a[3]) and re.fullmatch(r'\d{1,6}(?:\.\d{1,6})?',a[4]) and a[5] in ['隔离核查','边界复测','常规复核'],i+' 答案缺项或格式错误')
            values=a[:4]+[Decimal(a[4]),a[5]]
            wrong=[k for k,x,y in zip(['测点数','超差数','边界数','最大点','超出量','处置'],values,expected) if x!=y]
            risk=expected[5]=='隔离核查' and a[5]!='隔离核查'
            results[i,auto]={'人员':who,'毫秒':ms,'错误字段':wrong,'超差未建议隔离':risk}
    pairs=[{'编号':i,'手填':results[i,False],'预填':results[i,True],'差值秒':(results[i,False]['毫秒']-results[i,True]['毫秒'])/1000} for i,_,_ in plan]
    delta=sorted(x['差值秒'] for x in pairs)
    agg={}
    for k in ['手填','预填']:
        agg[k]={'中位秒':st.median(x[k]['毫秒'] for x in pairs)/1000,'错单':sum(bool(x[k]['错误字段']) for x in pairs),'错字段':sum(len(x[k]['错误字段']) for x in pairs),'超差未建议隔离':sum(x[k]['超差未建议隔离'] for x in pairs)}
    newly=[x['编号'] for x in pairs if x['预填']['错误字段'] and not x['手填']['错误字段']]
    unsafe=[x['编号'] for x in pairs if x['预填']['超差未建议隔离']]
    byperson={p:st.median(x['差值秒'] for x in pairs if x['手填']['人员']==p) for p in 'AB'}
    signal=not(flags or newly or unsafe) and delta[9]>0 and sum(delta)>0 and min(byperson.values())>0 and agg['预填']['错字段']<=agg['手填']['错字段']
    return {'试点':run,'范围':'尺寸核对自录，未核验身份、来源和现场真实性。不得推算整单工时。','配对数':30,'逐单节省中位秒':st.median(delta),'中位差参考区间秒':[delta[9],delta[20]],'合计净节省秒':round(sum(delta),3),'按手填人员分组的中位差秒':byperson,'提速单':sum(t>0 for t in delta),'质量':agg,'新增错单':newly,'预填漏隔离':unsafe,'切页或极端用时待核':flags,'判读':'出现局部提速信号，须现场复核' if signal else '证据不足或存在风险，需复盘','逐单':pairs}

if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('python -X utf8 field_check_time.py 原表目录 A记录.json B记录.json')
    try:
        result=audit(sys.argv[1],[json.loads(Path(p).read_text(encoding='utf-8-sig')) for p in sys.argv[2:]])
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError,TypeError,IndexError) as e:raise SystemExit('无法核验，请检查源表与记录。'+str(e))

