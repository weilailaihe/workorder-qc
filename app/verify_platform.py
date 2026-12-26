"""Run two synthetic technical checks. A success never implies competition acceptance."""
import os,json,io,time,sys,datetime
from pathlib import Path
import app
from gateways import MAIN,current,community
def run():
    if not app.cfg() or not (community() or os.getenv('OPC_URL')==MAIN):
        raise SystemExit('未配置可核验的网关。保持未核验状态。')
    a=app.np.full((300,400),190,app.np.uint8);a[140:144,60:320]=30
    img,_=app.vision(io.BytesIO(app.cv2.imencode('.png',a)[1].tobytes()))
    cases=[('T01','支架冲压件边缘有毛刺，抽检50件发现2件。','','毛刺'),('V02','铝壳转运后表面出现一道细长暗线，请结合图像判断。',img,'划伤')]
    results=[]
    for case,t,pic,y in cases:
        trace=dict(case=case,expected=y,model=os.environ['OPC_MODEL'],time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'))
        start=time.monotonic()
        try:
            pred,e,rid,u=app.infer(t,pic,trace)
            trace.update(actual=pred,match=pred==y,evidence=e,success=bool(rid and trace.get('finish')=='stop' and trace.get('usage',{}).get('total_tokens')))
        except Exception as err:trace.update(success=False,error=type(err).__name__)
        trace.update(ms=round((time.monotonic()-start)*1000));results.append(trace)
        if not trace['success']:break
    return dict(platform=current(),accepted_by_organizer=None,account_binding=None,scope='合成工单技术测试，网关返回不能代替赛事认定',records=results)
if __name__=='__main__':
    if sys.argv[1:]!=['--live']:raise SystemExit('需要 --live 才会向已配置网关发送两条合成样例')
    name='platform-main.json' if os.getenv('OPC_URL')==MAIN else 'platform-community-'+str(time.time_ns())+'.json'
    if Path(name).exists():raise SystemExit('已有主站记录，已停止，无新增费用')
    r=run()
    with open(name,'x',encoding='utf8') as f:json.dump(r,f,ensure_ascii=False,indent=2)
    print(name,[(x['case'],x['success'],x.get('match')) for x in r['records']])

