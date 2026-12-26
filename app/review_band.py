"""Summarise results without network. --live-main fills missing intermediate cases only."""
import datetime,json,time,os,io,sys,statistics
from pathlib import Path
from factory_ui import records,picture
from gateways import MAIN
from app import vision,infer
PROMPT='冷轧钢板表面特写。请按照片判断是否存在辊压或接触导致的线状划伤。若无法确认线状划伤，选待复核。'
def read(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines()] if p.exists() else []
def run(live=False):
    d=records();gate=json.loads(Path('gate.json').read_text())['gate']
    p=Path('review-main.jsonl')
    logs=read(Path('field-main.jsonl'))+read(p)
    by={x['name']:x for x in logs if x.get('ok')}
    rows=d['rows']
    band=[x for x in rows if gate<=x['score']<d['threshold']]
    print('band',len(band),'new',sum(x['name'] not in by for x in band),flush=True)
    if live:
        if os.getenv('OPC_URL')!=MAIN or not os.getenv('OPC_KEY') or os.getenv('OPC_MODEL')!='deepseek-v4.1-flash-1017' or len(band)>25:raise RuntimeError()
        for i,x in enumerate(band):
            if x['name'] in by:continue
            pic,_=vision(io.BytesIO(picture(x['name'])))
            start=time.monotonic()
            log=dict(**x,case='B%02d'%(i+1),time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),gateway='opencsg.com',model=os.environ['OPC_MODEL'])
            lab,e,_,_=infer(PROMPT,pic,log)
            if log['http']!=200 or log['finish']!='stop' or not log['request_id']:raise RuntimeError()
            log.update(pred=int(lab=='划伤'),label=lab,evidence=e,ok=True,ms=round((time.monotonic()-start)*1000))
            with p.open('a',encoding='utf8') as f:f.write(json.dumps(log,ensure_ascii=False)+'\n')
            by[x['name']]=log
            print(log['case'],lab,log['ms'],flush=True)
    def stats(xs):
        tp=sum(x['y'] for x in xs);return dict(n=len(xs),tp=tp,fp=len(xs)-tp,fn=98-tp)
    high=[x for x in rows if x['score']>=.74]
    print('high',stats(high),'tiered',stats(high+band))
    if any(x['name'] not in by for x in band):return
    res=[by[x['name']] for x in band]
    print('model',sum(x['pred'] for x in res),sum(x['pred']*x['y'] for x in res),'if model used as gate',stats(high+[x for x in res if x['pred']]))
    print('tokens',[(k,sum(x['usage'][k] for x in res)) for k in ('prompt_tokens','completion_tokens','total_tokens')])
    print('med',statistics.median(x['ms'] for x in res))
if __name__=='__main__':run(sys.argv[1:]==['--live-main'])

