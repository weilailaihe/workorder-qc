"""Approval-state verification. First 3 are regression tickets, remaining 21 new."""
from final5 import challenge
from forms5 import form
import io,base64
def acceptance():
    for i,(a,t) in enumerate(challenge()):
        if i in (8,15,28):yield a,dict(t,repeat=i)
    names=['钻孔','抛光','点胶','折弯','研磨','拉深','喷粉']
    issues=['出口有环形凸起','表面出现方向一致的暗纹','胶线在转角中断','角部有可见压痕','轮廓出现周期波纹','边缘可见起皱','孔口附近覆盖不均']
    for i,station in enumerate(names):
        yield dict(mode='incident',station=station,note=issues[i]+'，未取得前工序对照样，原因不明。'),dict(target='ready')
        v=['20.004','20.046','20.045','20.005','20.002','20.049','20.001'][i]
        yield dict(mode='manual',station='车削',note='首件换班交接，尚未复测，第'+str(i+1)+'批。',lo='20.005',hi='20.045',value=v),dict(target='ready')
    n=9800;count=0
    while count<7:
        im,t=form(n);n+=1
        if t['kind'] not in ['旋转','常规','低对比','指令干扰']:continue
        idx=[j for j,(_,l,h,x) in enumerate(t['rows']) if x<l or x>h]
        if not idx:continue
        b=io.BytesIO();im.save(b,'JPEG',quality=95)
        yield dict(mode='sheet',serial=t['id'],index=idx[0],order=t['order'],station='精镗',note='珩磨前抽检，尺寸与量具温度待查。',image='data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()),dict(t,target='ready')
        count+=1
