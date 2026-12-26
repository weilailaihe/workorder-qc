"""From the fixed CR7 test cohort take 12 positive and 12 negative photographs. No annotations sent."""
from app import infer,vision
from pathlib import Path
import json,io,random,zipfile,os,time,datetime,sys
def selection():
    rows=json.loads(Path('factory.json').read_text())['rows']
    r=random.Random(45671)
    sel=[row for y in [0,1] for row in r.sample([x for x in rows if x['y']==y],12)]
    r.shuffle(sel)
    return sel
def run():
    assert sys.argv[1:]==['--live-main']
    assert os.environ['OPC_URL']=='https://opencsg.com/aigateway/v1/chat/completions'
    assert os.environ['OPC_MODEL']=='deepseek-v4.1-flash-1017' and os.environ.get('OPC_KEY')
    p=Path('field-main.jsonl')
    prev=[json.loads(x) for x in p.read_text(encoding='utf8').splitlines()] if p.exists() else []
    z=zipfile.ZipFile('cr7-demo.zip')
    for i,x in enumerate(selection()):
        if i<len(prev):
            assert prev[i]['name']==x['name']
            continue
        pic,_=vision(io.BytesIO(z.read('CR7-DET/CR7-DET/image/'+x['name'])))
        start=time.monotonic()
        log=dict(**x,case='R%02d'%(i+1),time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),gateway='opencsg.com',model=os.environ['OPC_MODEL'])
        try:
            lab,e,_,_=infer('冷轧钢板表面特写。请按照片判断是否存在辊压或接触导致的线状划伤。若无法确认线状划伤，选待复核。',pic,log)
            log.update(pred=int(lab=='划伤'),label=lab,evidence=e,ok=True)
        except Exception as exc:log.update(ok=False,error=type(exc).__name__,status=getattr(getattr(exc,'response',None),'status_code',None))
        log['ms']=round((time.monotonic()-start)*1000)
        with p.open('a',encoding='utf8') as f:f.write(json.dumps(log,ensure_ascii=False)+'\n')
        print(i+1,log.get('label'),log.get('error'),log.get('status'),log.get('usage'),flush=True)
        if not log['ok']:break
if __name__=='__main__':run()

