"""Run with python verify_live.py. Never uses offline fallback."""
import os,getpass,json,time
from datetime import datetime
from pathlib import Path
from app import infer,vision,cv2,np,io
def main():
    url=os.environ['OPC_URL']
    from gateways import MAIN
    if url!=MAIN:raise SystemExit('OpenCSG main gateway only')
    print(url,os.environ['OPC_MODEL'])
    print('将向上方接口发送两份合成工单，可能消耗额度或产生费用。')
    if input('确认账号、赛区及计费后输入 YES 继续：')!='YES':return
    if not os.getenv('OPC_KEY'):os.environ['OPC_KEY']=getpass.getpass('Gateway Key: ').strip()
    if not os.environ['OPC_KEY']:return
    a=np.full((300,400),190,np.uint8)
    a[140:144,60:320]=30
    img,_=vision(io.BytesIO(cv2.imencode('.png',a)[1].tobytes()))
    out=Path('live-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.jsonl')
    for case,note,pic,target in [('T01','支架冲压件边缘有毛刺，抽检50件发现2件。','','毛刺'),('V02','铝壳转运后表面出现一道细长暗线，请结合图像判断。',img,'划伤')]:
        row=dict(case=case,synthetic=True,time=datetime.now().astimezone().isoformat(),model=os.environ['OPC_MODEL'],expected=target)
        start=time.monotonic()
        try:
            audit={}
            kind,_,rid,usage=infer(note,pic,audit)
            if not rid or audit.get('finish')!='stop':raise ValueError()
            row.update(endpoint=audit['endpoint'],http=audit['http'],finish=audit['finish'])
            row.update(success=True,actual=kind,match=kind==target,request_tail=str(rid)[-6:] if rid else None,
                       tokens={k:v for k,v in (usage or {}).items() if k in ('prompt_tokens','completion_tokens','total_tokens') and isinstance(v,int)})
        except Exception as e:
            row.update(success=False,error=type(e).__name__,status=getattr(getattr(e,'response',None),'status_code',None))
        row['ms']=round((time.monotonic()-start)*1000)
        with out.open('a',encoding='utf8') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
        print(row)
        if not row['success']:break
    print(out)
if __name__=='__main__':main()
