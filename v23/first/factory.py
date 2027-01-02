"""Protocol-only simulator. Does not import the classifier, application, or training data.
Test partitions hold out product, event scenarios, and rendering code from development.
Not an externally administered blind trial.
"""
from protocol import *
from random import Random
from decimal import Decimal as D
PARTS='气门摇臂 阻尼片 活塞环 随动轮 水冷板 变速叉 主减壳 锁紧螺母 遮光板 偏心套 针阀芯 引导架 蜗杆 差速器壳 喷嘴座 传动节 高压触头 配流盘 卷边管 扭力臂 拉杆球头 轴瓦 缸筒 阀针'.split()
CELL='锻后线 气密台 珩磨区 钎焊线 终拧台 激光量测室 分选岛 清洁线'.split()
WHO=['保管员','质量主管','检验员','客户']
def event(k,target,seed,stream):
 """4 required attributes. 0 definite failure, 2 unresolved, 1 confirmed.
 Each negative variant records exactly one primary shortfall; the others are not inferred from generated text.
 """
 r=Random(seed);i=r.randrange(4);n=r.randint(60,860);a=r.randint(4,n-2);z=r.randint(121,950);x=PARTS[r.randrange(len(PARTS))]
 g='齐缺查'.index(target)
 flags=[1]*4
 if g:
    flags=[None]*4
    flags[i]=0 if g==1 else 2
 y='缺'if 0 in flags else '查'if 2 in flags else '齐'
 facts=[
 [
 [f'寄售仓确认{z}号实物已隔离至专架，隔离流水登记完成',f'转仓后已经在新库隔离{z}号实物，台账同步登记',f'库房门禁恢复，{z}号实物在隔离区单放，正式隔离登记已补录',f'仓单拆分，子件{z}已经独立封存，隔离明细登记齐备'],
 [f'隔离并登记的是同箱另一件，{z}号仍在合格架',f'移仓只改了隔离库位代码，{z}号实物未单放',f'实物已锁定，但{z}号隔离登记因断网未写入',f'隔离台账中{z}号已登记，后来解锁又运回线边混放'],
 [f'封存签只余尾号，无法确认隔离的是不是{z}号',f'转仓当日两地库管记录相反，{z}号是否实际隔离无法确认',f'库存迁移丢了登记流水，{z}号有无隔离登记不能核实',f'封存标签被拆，是否重新隔离{z}号不明']
 ],
 [
 [f'文件{z}由质量主管本人亲签，正式认可本轮验证有效，归档员只是上传',f'质量主管本人在{z}版验证有效栏正式签字，本轮纸本与扫描件一致',f'设备搬迁后本轮验证有效，质量主管已亲笔签认，原件在册{z}',f'换料后第{z}次为本次验证，质量主管本人签署验证有效结论'],
 [f'质量主管口授，记录员代签第{z}号验证有效，主管本人未签',f'本轮质量主管只批阅附件{z}，未签有效结论',f'主管签的是搬迁前的验证有效页，本轮{z}号未签',f'第{z}号验证单主管只签认可试行，有效性明确不通过'],
 [f'档案{z}唯一落款被涂污，无法辨认是否质量主管本人',f'档案{z}签名栏扫描缺页，无法确认是否签字',f'换线前后页码混装，{z}号有效签字对应哪轮无法确定',f'第{z}页只残留签字，有效还是无效的意见无法辨认']
 ],
 [
 [f'剔除陪测样棒后{n}件正式件，逐件复验合格{n}件',f'两箱分别有{a}件与{n-a}件，全部{n}件正式件逐一复测均合格',f'双班合计交付{n}件正式件，全数逐一复验合格，新老班无漏件',f'两段复测汇总，{n}件正式件全部复测，每件都在允许区间'],
 [f'合格的{n}只仅是陪测样棒，正式件没有复验',f'首箱{a}件逐一复验合格，整批共{n}件，其余未做',f'整批{n}件正式件只做混样抽测，未逐件复验',f'{n}件正式件逐一复测完毕，{a}件合格，余件仍有超差'],
 [f'同箱样棒和正式件的复验表混在一起，{n}条数据的对象不明',f'两箱重检表合计{n}行，序号重叠，不能确认是否覆盖全批',f'记录{n}件复测合格，逐件还是抽检的栏位丢失，无法判断',f'{n}件复验报告判定行被水浸，是否全部合格无从确定']
 ],
 [
 [f'客户签发正式全批无条件让步函第{z}号，收货方已确认有效',f'客户订正附件后以书面形式无条件批准本批{n}件全部让步',f'客户书面批复覆盖两托合计{n}件即整批，均无条件让步接收',f'客户续签全批书面无条件让步批准第{z}号，现仍有效'],
 [f'全批{n}件让步只有客户电话许可，没有书面同意',f'客户函{z}号写明必须加做盐雾测试后才允许整批让步，有条件',f'两托共{n}件，客户书面无条件批准只涉及其中{a}件',f'客户终止了原全批无条件让步许可第{z}号，现已失效'],
 [f'客户文件{z}签章处残破，无法判断书面让步是否正式签发',f'客户批复缺少第{z}页附件，是否有让步条件不明',f'客户函中两托标签模糊，{n}件是否都获批准不能确定',f'客户第{z}号函与同日撤销函时间无法区分，现时是否批准未知']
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
