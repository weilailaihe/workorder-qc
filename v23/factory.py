"""Protocol-only simulator. Does not import the classifier, application, or training data.
Test partitions hold out product, event scenarios, and rendering code from development.
Not an externally administered blind trial.
"""
from protocol import *
from random import Random
from decimal import Decimal as D
PARTS='转子轴 镶块 齿条 密封圈 阀座 销轴 冷板 泵体 加强筋 压套 套筒 芯杆 轴盖 左支耳 侧围板 钩头 连杆盖 活塞销 凸缘盘 卡簧 垫圈 极柱 轴端帽 平键'.split()
CELL='倒角区 车铣中心 铣槽台 端面磨 终拧区 低压铸造线 冷却工段 平面度检测室'.split()
WHO=['保管员','质量主管','检验员','客户']
def event(k,target,seed,stream):
 """4 required attributes. 0 definite failure, 2 unresolved, 1 confirmed.
 Each negative variant records exactly one primary shortfall; the others are not inferred from generated text.
 """
 r=Random(seed);i=r.randrange(4);n=r.randint(175,2400);a=r.randint(4,n-2);z=r.randint(1001,8800);x=PARTS[r.randrange(len(PARTS))]
 g='齐缺查'.index(target)
 flags=[1]*4
 if g:
    flags=[None]*4
    flags[i]=0 if g==1 else 2
 y='缺'if 0 in flags else '查'if 2 in flags else '齐'
 facts=[
 [
 [f'本件移交到隔离站，实物锁入专柜，隔离台账{z}已完成登记',f'隔离登记{z}已入账，现场清点确认本件单放在隔离区',f'扫码补记后隔离登记已生效，编号{z}的本件实物单独封存',f'{z}号件经拆包后移入专用隔离笼，交接簿上已正式登记隔离'],
 [f'封存本件后库管提交台账第{z}行，登记未保存',f'隔离台账上有第{z}件，实物只贴了标识仍在正常货架混放',f'第{z}号实物只做了系统拦截，仍未隔离',f'库管锁好{z}号实物，隔离登记写入失败，后续尚未补办'],
 [f'交接后{z}号隔离记录的页码重叠，无法确认实物是否还在隔离区',f'隔离单{z}污损，不能确认隔离区实际收到的是哪件',f'隔离货架验收照缺失，库管与收货人说法相反，第{z}件去向不明',f'本件现场已单独封存，第{z}行登记内容模糊，入账情况不能确认']
 ],
 [
 [f'质量主管正式签认本次整改验证有效，签字原件编号{z}',f'线体恢复前，质量主管本人在第{z}号原件亲笔签字，确认本轮验证有效',f'质量主管本人签发{z}号正式验证结论，本轮措施有效',f'本轮复核页{z}由质量主管亲签，结论明确记为整改有效'],
 [f'本轮申请表{z}由质量主管亲签，验证结果为不通过',f'第{z}号验证有效栏填有质量主管名字，签名由助理代签',f'主管参加了第{z}次验证会，只在签到册签名，未签当次验证意见',f'质量主管对第{z}号本轮结果只表示口头认可，书面栏留空'],
 [f'签批原件{z}署名处残损，无法确认本人身份',f'审核页{z}签字日期已磨损，无法确认对应的验证轮次',f'主管本人正式签名清晰，但第{z}号验证结论被遮挡，有效性不明',f'整改卷宗{z}重新扫描后，质量主管签名是否齐备无法核实']
 ],
 [
 [f'正式件共{n}件，分别装在两筐，{a}件及{n-a}件，逐件重检均合格',f'本批三托分别有{a}件、{n-a-1}件、1件，合计{n}件正式件逐件复测通过',f'正式件一共{n}件，每件均完成复测并合格，复核清册已封存',f'整批{n}件正式件已逐一重测，合格数与正式件总数相同，全部通过'],
 [f'正式件共{n}件，只完成{a}件复测，其余排到下班次',f'{n}件正式件已逐一重检，有{a}件不合格需退修',f'本批{n}件只做抽样复验，样品全部合格',f'正式件{n}件均未复验，只测过同材质的样块'],
 [f'本批有{n}件，复验底单丢失，不能核实合格数量',f'交接页有{a}件显示复测通过，但整批件数不明',f'重检记录有{n}条，工件编号有重复，是否覆盖全部正式件无法判断',f'本批有{n}件正式件，复验原件的判定栏缺页，结果不清楚']
 ],
 [
 [f'第{z}号批复由客户书面签发，准许整批无条件让步',f'客户盖章原件{z}明确批准本批全部让步接收，无附加条件',f'全部{n}件即本批全部产品，已获客户无条件书面让步批准',f'整批特许申请{z}已收到客户正式书面批复，批准全批无条件让步'],
 [f'客户的盖章许可{z}只涉及外箱首层，不覆盖整批',f'第{z}号客户书面批复附条件，需返工后才准让步',f'客户对让步申请{z}只给了口头答复，没有正式书面批准',f'客户已书面撤销第{z}号全批让步许可'],
 [f'客户书面许可第{z}号缺少范围附件，批准件数不明',f'批复{z}只有首页，是否另附让步条件无法确认',f'客户函{z}的同意和拒绝两个选项均有墨迹，批准情况不清楚',f'申请{z}的签发页遗失，是否已获客户批准暂不能核实']
 ]]
 t=facts[k][g][i]
 return dict(kind=k,y=y,fact=t,product=x,attributes=flags,origin=stream,group=f'{stream}-{k}-{g}-{i}',seed=seed)
def order(j,a,body):
 r=Random(a['seed']+771)
 lot='YC'+str(r.randint(100000,999999));part='Q'+str(j+53000);rev='V'+str(r.randrange(2,50));sta=r.choice(CELL);k=a['kind']
 obj=dict(lot=lot,part=part,rev=rev,station=sta)
 rows=[];low=r.randrange(7000,80000);top=low+r.randint(10,81)
 gauge=r.choice(['K1','K2','K3','K4']);start=r.randint(801,1200)
 alerts=dict(gauge=gauge,**{'from':start,'to':start+r.randint(2,6)})
 for z in range(r.randint(3,9)):
    g=r.choice(['K1','K2','K3','K4']);val=r.choice([low-1,low,low+1,top-1,top,top+1]if not z and r.random()<.5 else [low+4,top-3])
    ref=val if r.random()<.92 else val+r.choice([1,-1,10])
    unit=r.choice(['mm','um','mm']);eunit=r.choice(['μm','mm'])
    show=lambda y,u:str(D(y)/1000) if u=='mm'else str(y)
    rows.append(dict(lot=lot,part=part,point='D'+str(z+1),station=sta,source=f'AC{j}-{z}',time=start-2+z,cal=True,gauge=g,unit=unit,independent=True,min=show(low,unit),max=show(top,unit),value=show(val,unit),copy=show(val,unit),report=show(val,unit),eventUnit=eunit,event=show(ref,eunit)))
 note=dict(**obj,seq=r.randint(51,95),source='R'+part,form='原件',role=WHO[k],text=body)
 notes=[note]
 other=['料已移送，隔离单签字完成','主管未在验证结论页签字','复验范围和结果无法确认','收到整批无条件让步书面批复']
 for no,x in enumerate(['lot','part','rev','station','seq']):
    ns={**note,'seq':note['seq']+8+no,'text':other[(k+no)%4],'source':note['source']+'-'+str(no)}
    ns[x]=ns[x]+'b' if x!='seq'else note['seq']-4;notes.append(ns)
 r.shuffle(notes)
 return dict(id='YC-'+str(j+100000),product=a['product'],kind=k,rows=rows,notes=notes,alert=alerts,**obj)
def reference(o):
 def num(x,u):return D(str(x))*({'mm':D(1000),'um':D(1),'μm':D(1)}[u])
 breach=conflict=False;hits=[];lots=set();objects=set()
 for z,x in enumerate(o['rows'],1):
    lo,hi,*xx=[num(x[key],x['unit'])for key in ['min','max','value','copy','report']];xx.append(num(x['event'],x['eventUnit']))
    breach|=not(lo<min(xx) and max(xx)<hi)
    conflict|=len(set(xx))>1
    a=o['alert']
    if x['time']in range(a['from'],1+a['to'])and x['gauge']==a['gauge']:
        hits.append(z);lots.add(x['lot']);objects.add((x['lot'],x['part']))
 eligible=[(n['seq'],i)for i,n in enumerate(o['notes'],1)if all(n[f]==o[f]for f in ['lot','station','rev','part'])]
 return dict(numbers=[int(breach),int(conflict)],hits=hits,line=max(eligible)[1],batches=sorted(lots),parts=len(objects))
