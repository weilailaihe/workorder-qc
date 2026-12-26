"""Offline paired pilot. No sample results are written to disk."""
import csv,random,sys,statistics as st,math
from pathlib import Path
fields='工单编号 原流程人员 辅助流程人员 必填字段数 原流程秒 辅助秒 原漏填数 辅助漏填数 原错误放行 辅助错误放行'.split()
def design():
    seq=['A','B']*15
    random.Random(731).shuffle(seq)
    return [[f'P{i+1:02d}',p,'B' if p=='A' else 'A'] for i,p in enumerate(seq)]
def summarize(rows):
    plan={a[0]:a for a in design()};pairs=[]
    for row in rows:
        if len(row)!=10 or plan.pop(row[0],None)!=row[:3]:raise ValueError('工单重复、编号、人员分配或列数有误')
        if not all(row[3:]):raise ValueError(row[0]+' 数据不全，不能把空值算作零')
        n,t0,t1,m0,m1,e0,e1=map(int,row[3:])
        if min(n,t0,t1)<=0 or not 0<=m0<=n or not 0<=m1<=n or not {e0,e1}<={0,1}:raise ValueError(row[0]+' 数值超出范围')
        pairs.append((n,t0,t1,m0,m1,e0,e1))
    if plan:raise ValueError('需完成全部 30 对工单')
    n,t0,t1,m0,m1,e0,e1=zip(*pairs)
    delta=[a-b for a,b in zip(t0,t1)]
    return {'配对数':len(pairs),'原流程中位秒':st.median(t0),'辅助中位秒':st.median(t1),'逐单节省中位秒':st.median(delta),'提速工单':sum(x>0 for x in delta),'原漏填率':sum(m0)/sum(n),'辅助漏填率':sum(m1)/sum(n),'原误放数':sum(e0),'辅助误放数':sum(e1),'新增误放工单':[f'P{i:02d}' for i in range(1,31) if any(r[0]==f'P{i:02d}' and r[8]=='0' and r[9]=='1' for r in rows)]}
if __name__=='__main__':
    if sys.argv[1:]==['--create']:
        with open('现场试点空表.csv','x',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows([fields]+[r+['']*7 for r in design()])
    elif sys.argv[1:]==['--test']:
        test=[x+['8','85','80','2','1','0','0'] for x in design()]
        test[0][-1]='1'
        assert summarize(test)['新增误放工单']==['P01']
        assert summarize(test)['逐单节省中位秒']==5
        for bad in [test[:-1],test[:-1]+[test[0]],test[:-1]+[test[-1][:3]+['']*7]]:
            try:summarize(bad)
            except ValueError:continue
            raise AssertionError()
        print('PASS synthetic paired analysis and incomplete data checks')
    elif len(sys.argv)==2:
        try:
            with open(sys.argv[1],encoding='utf-8-sig',newline='') as f:
                parser=csv.reader(f)
                if next(parser,None)!=fields:raise ValueError('表头不一致')
                for k,v in summarize(list(parser)).items():print(k,v)
        except ValueError as ex:raise SystemExit(str(ex))
    else:raise SystemExit('python pilot.py 已填表.csv')

