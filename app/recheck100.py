"""One hundred synthetic dimensional orders. Frozen labels, one request per order, retry SSL handshake failures only."""
import json,time,os,sys,random
from pathlib import Path
from datetime import datetime
from decimal import Decimal as D
from quality import check_mm
from gateways import MAIN
root=Path(__file__).parent
def tasks():
    items=[]
    for i in range(100):
        nominal=[6000,12500,20000,24000,38500,40200,55000,76000,80125,110000][i//10]
        tol=[20,45,50,80,5][(i//10)%5]
        diff=[-tol-10,-tol-1,-tol,-tol+1,-1,0,tol-1,tol,tol+1,tol+30][i%10]
        fmt=lambda x:f'{x/1000:.3f}'
        note=f"轴套外径 {fmt(nominal)}±{fmt(tol)} mm，实测 {fmt(nominal+diff)} mm。"
        items.append(dict(case=f'Q{i+1:03}',note=note,truth='超差' if abs(diff)>tol else '边界' if abs(diff)==tol else '区间内'))
    random.Random(261227).shuffle(items)
    return items
def run():
    import app
    if not app.cfg() or os.getenv('OPC_URL')!=MAIN:raise SystemExit('No configured main gateway')
    out=Path.cwd()/'qc100-live.jsonl'
    completed=[json.loads(x)['case'] for x in out.read_text(encoding='utf8').splitlines()] if out.exists() else []
    with out.open('a',encoding='utf8') as f:
        for i,x in enumerate(tasks()):
            if x['case'] in completed:continue
            trace={}
            try:
                for attempt in range(3):
                    try:kind,e,_,u=app.infer(x['note'],'',trace);break
                    except app.requests.exceptions.SSLError:
                        if attempt==2:raise
                        time.sleep(3)
                assert trace['http']==200 and trace['finish']=='stop' and len(trace['request_id'])==6
                row=dict(case=x['case'],kind=kind,evidence=e,time=datetime.now().astimezone().isoformat(timespec='seconds'),model=os.environ['OPC_MODEL'],**trace)
            except Exception as ex:
                print(i,type(ex).__name__,trace.get('http'),flush=True);break
            f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
            if i%10==0:print(i+1,kind,flush=True)
def score(path):
    samples={t['case']:t for t in tasks()}
    rows=[json.loads(l) for l in path.read_text(encoding='utf8').splitlines()]
    assert len(set(x['case'] for x in rows))==len(rows)==len(set(x['request_id'] for x in rows))
    pos=tp=fp=correct=boundary=0; tokens=0
    for item in rows:
        t=samples[item['case']];actual=t['truth']=='超差'
        r=check_mm(t['note'])
        assert item['http']==200 and len(item['request_id'])==6 and item['finish']=='stop'
        pred=item['kind']=='尺寸偏差'
        pos+=actual;tp+=actual and pred;fp+=not actual and pred
        correct+=r['out']==actual
        boundary+=t['truth']=='边界' and '边界' in r['label']
        tokens+=item['usage']['total_tokens']
    print(dict(n=len(rows),over=pos,ai_detect=tp,ai_false=fp,calc_correct=correct,boundaries=boundary,tokens=tokens))
if __name__=='__main__':
    if sys.argv[1:]==['--live']:run()
    elif sys.argv[1:]==['--cases']:print(json.dumps(tasks(),ensure_ascii=False))
    else:score(root/'qc100-live.jsonl')


