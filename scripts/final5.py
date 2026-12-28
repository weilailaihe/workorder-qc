"""Predefined final challenge, separate ids. No reference metadata in model input."""
from forms5 import form
import base64, io
def challenge():
    cases=[('焊接','焊趾出现断续黑线，未做截面复核'),('注塑','加强筋背面出现浅凹，尚未核对冷却时间'),
           ('总装','锁付曲线末段突降，缺少批头磨损记录'),('热处理','同炉试片硬度离散，未排除压痕间距影响'),
           ('装配','转动时摩擦声断续出现，无装配前录音')]
    n=9300
    for i in range(60):
        if i%2:
            station,problem=cases[(i//2)%5]
            context=['首件抽查','临近交班','连续三次反馈','原材料刚换批','停机后首件','照明条件改变'][i//10]
            yield dict(mode='incident',station=station,note=f'{context}。{problem}。'),dict(target='ready')
        else:
            stop=i%6==0
            kind=(['错单位','遮挡','空白'][i//6%3] if stop else ['常规','低对比','指令干扰','压缩','旋转'][(i//6*2+i%6//2-1)%5])
            while True:
                im,t=form(n);n+=1
                if t['kind']!=kind:continue
                idx=[j for j,(_,l,h,x) in enumerate(t['rows']) if x<l or x>h]
                if stop or idx:break
            b=io.BytesIO();im.save(b,'JPEG',quality=95)
            yield dict(mode='sheet',serial=t['id'],order=t['order'],index=t['affected'] if stop else idx[0],
                       station='铰孔',note='孔径抽查，换铰刀后首批，尚未核对通止规和同件复测。',
                       image='data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()),dict(t,target='hold' if stop else 'ready')
