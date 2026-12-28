"""Separate post-fix set. None of the first 48 ticket descriptions are reused."""
import base64,io,random
def cohort():
    from forms5 import form
    cases=[('压铆','螺母压入后在壳体中转动，压力曲线少一段，尚未测扭矩'),
        ('冲压','边缘在清洗后发现月牙形细纹，现场没有清洗前照片，换角度观察结果待补'),
        ('烤漆','门板边角出现透明小泡，只有烘箱设定温度，没有工件实际温度记录'),
        ('切槽','槽口顺着走刀方向出现细屑，未做放大检查，需区分毛刺与附着物'),
        ('气密检测','充气夹紧后压力缓慢下降，接头和夹具未分别试漏')]
    rng=random.Random(138247)
    seen=set()
    for i in range(36):
        if i%6==0:
            while True:
                n=rng.randrange(1500,9300)
                p,r=form(n)
                if n in seen or r['kind'] not in ['常规','低对比','旋转']:continue
                indexes=[j for j,(_,l,u,x) in enumerate(r['rows']) if x<l or x>u]
                if indexes:break
            seen.add(n);f=io.BytesIO();p.save(f,'JPEG',quality=95)
            yield dict(mode='sheet',serial=r['id'],order=r['order'],index=indexes[0],station='精磨终检',note=f'第{i//6+1}批。磨削后尺寸待查，缺少热平衡记录和同件复核结果。',image='data:image/jpeg;base64,'+base64.b64encode(f.getvalue()).decode()),r
        else:
            group,desc=cases[i%6-1];extra=['此前有停机','一周内首次出现','同批另有两件待查','异常集中于夜班','上游记录缺少确认人','换批后首次抽验'][i//6]
            yield dict(mode='incident',station=group,note=f'样本 Z{200+i}。{desc}。{extra}。'),None
