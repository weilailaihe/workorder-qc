"""Development simulations. Gold states defined by the event inserted, not by parsing the output."""
from protocol import *
import random
industries=[('汽车零部件','制动支架','钻削',600),('新能源及储能','电池托盘','辊压',500),('光伏制造','边框连接座','冲孔',400),('精密机械','定位销','外圆磨',500),('电子元器件','连接器','端子压接',400),('风电装备','塔筒门框','镗削',300),('新工序','陶瓷导轮','等静压后精整',300)]
examples=[
[['实物逐件入隔离区，库管核对登记并签收','客户现场完成隔离，已清点实物并注明登记号','回收件已封存，现场签收与登记相符'],['仅做系统冻结，实物尚未核对','交货给客户，仍未收到隔离回执','计划隔离，仓库没有收到实物'],['去向不明，缺失原始凭证','两份原件相互矛盾，无法核实']],
[['质量主管已在效果验证页签字确认有效','本轮有效性结论由质量主管正式签署','质量主管在复验有效结论签字确认'],['只有检验员签字，主管未签','质量主管在计划单签字，验证意见仍为空白','质量主管撤回原有效性签名'],['原件丢失，无法判断','两张验证原件结论冲突']],
[['正式件全数复测通过','本批逐件复验，结果全部合格','本次正式产品每件复查均通过'],['仅抽样复测，余下未检','全批复验发现一件不合格','抽检通过，部分结果沿用初检'],['检验原件丢失，无法判断','同一序号两份复验结论互相矛盾']],
[['客户书面批准全批无条件让步','整批获得客户无条件书面认可','客户无条件同意全批接收并签署'],['只有口头许可，书面审批未办','客户书面让步仅限两件','客户已撤回让步签名'],['签字原件丢失，无法判断','客户留存两份原件冲突']]]
def order(i,industry,product,station,k,text,values,style=0):
    rng=random.Random(7813+i)
    lot='B'+str(110000+rng.randrange(800000));ident=f'WO-{i+100001}'
    scope=dict(lot=lot,station=station,part='J'+str(rng.randint(11,98)),rev='R'+str(rng.randint(2,9)))
    lo,hi,a,b,c,e=values
    row=dict(lot=lot,point='M01',min=lo,max=hi,value=a,copy=b,report=c,event=e,source='ACQ-'+ident,independent=True,unit='mm',time=410,cal=True,gauge='G6')
    notes=[]
    for j,txt in enumerate([text,rng.choice(examples[k][rng.randrange(2)]),rng.choice(examples[k][rng.randrange(2)])]):
        rec=dict(**scope,text=txt,seq=[20,10,30][j],role=['仓库','质量主管','检验员','客户'][k],form='原件',source='F'+str(j+1)+'-'+ident)
        if j==2:
            attr=['lot','part','station','rev'][style%4];rec[attr]+='X'
        notes.append(rec)
    rng.shuffle(notes)
    return dict(id=ident,product=product,industry=industry,**scope,kind=k,rows=[row],notes=notes)
def mm(x):return f'{x//1000}.{x%1000:03d}'
def make():
    r=random.Random(830173)
    samples=[]
    for ind,prod,op,count in industries:
        for j in range(count):
            i=len(samples)
            k=r.randrange(4);y=r.choice([0,0,1,1,2]);t=r.choice(examples[k][y]);extra=r.choice(examples[k][int(not y)])
            text=r.choice([t,'上批'+extra+'。本次则是'+t,'本件最新情况，'+t+'。邻线'+extra,'相邻线'+extra+'，但本线'+t,'旧稿记为'+extra+'，现查原件，'+t])
            lo=r.randrange(7000,27000);hi=lo+r.choice([12,30,40]);normal=r.randint(lo+1,hi-1);bad=r.choice([lo-1,hi+1,lo,hi])
            v=r.choice([[normal]*4,[bad]*4,[normal]*3+[bad],[normal,normal,bad,bad],[normal,normal,normal,normal+1]])
            z=order(i,ind,prod,op,k,text,list(map(mm,[lo,hi,*v])),i)
            flag=int(any(n<=lo or n>=hi for n in v));conflict=int(len(set(v))>1)
            if j%20 in (0,1,2,3):
                x=j%20
                if x==0:z['rows'][0]['cal']=False;conflict=1
                if x==1:z['rows'][0]['independent']=False;conflict=1
                if x==2:
                    n=next(a for a in z['notes']if a['seq']==20);z['notes'].append(dict(n,text=extra));y=2
                if x==3:z['notes']=[n for n in z['notes']if n['seq']==30];y=2
            samples.append([z,[flag,conflict,'齐缺查'[y]]])
    return samples
if __name__=='__main__':
    x=make();p=kernel([dict(order=o)for o,y in x])
    bad=[(i,r['code'],x[i][1])for i,r in enumerate(p)if x[i][1]!=r['code']]
    print(len(x),len(bad),[x[i][0]['notes'] for i,*_ in bad[:1]])
    save(H/'private/synthetic.json',dict(n=len(x),different=bad,ms=[r['ms']for r in p],digest=hashdata(x)))
