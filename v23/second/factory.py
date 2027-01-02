"""Protocol-only simulator. Does not import the classifier, application, or training data.
Test partitions hold out product, event scenarios, and rendering code from development.
Not an externally administered blind trial.
"""
from protocol import *
from random import Random
from decimal import Decimal as D
PARTS='导流罩 轮辋 绝缘垫 密封座 保险片 钢背 接线柱 平衡轴 转向节 配重块 分流器 簧座 叶轮 油封壳 外齿圈 桥壳 冷却管 牵引座 挡圈 摩擦片 风叶 机座 螺杆 膜片'.split()
CELL='粗磨线 动平衡工段 工装间 圆度测量台 二次加工区 外观终检线 冷压台 回火区'.split()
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
 [f'暂存点第{z}号料已进隔离笼，保管员完成正式台账登记',f'保管员将{z}号件锁进红柜，隔离记录已入账',f'正式隔离记录第{z}号已生效，本件在隔离间独立存放',f'寄存的这件已在隔离区，隔离台账第{z}行确认登记成功'],
 [f'实物已经搬进隔离区，登记第{z}笔时保存失败，至今没有补登',f'现场在原过道找到{z}号，虽然账上已登记隔离，实物仍和普通件混放',f'第{z}件只做隔离申请，目前实物尚未隔离',f'第{z}号在封存架单放，隔离记录因库位编码错误被拒，未能录入'],
 [f'隔离柜记录第{z}行有水渍，哪件在柜里不清楚',f'{z}号入柜录像和出入簿记载不一致，不能确认当前是否在柜',f'记录第{z}行显示已入账，实物是否单独存放却查不到',f'本件现场确认单放，台账第{z}行墨迹褪色，登记状态不明']
 ],
 [
 [f'异常{z}已经复盘，质量主管在本轮验证单亲笔签字，正式确认纠正有效',f'整改项{z}的本次验证单保留原件，质量主管本人正式签名认可有效',f'在本轮效果确认单第{z}栏，质量主管本人已签署措施有效意见',f'本轮效果由质量主管本人签认，正式签字页{z}载明验证有效'],
 [f'编号{z}的本次验证只取得工程部签章，质量主管拒签',f'{z}号处置单只取得质量主管到会签到，验证有效意见没有签署',f'第{z}册为本轮整改资料，质量主管正式签署了验证不通过的意见',f'验证单{z}上的质量主管签名由文员代签，事后未追签'],
 [f'第{z}次整改的签批原件只剩半张，无法判断质量主管认可的结论',f'验证附件第{z}页签字人姓名模糊，不能核实是主管本人',f'验证记录第{z}项保留两个相反结论，没有日期，现行意见无法判定',f'新旧两轮共用第{z}号附件，签字属于哪轮不清楚']
 ],
 [
 [f'本批两托分别有{a}件和{n-a}件，合计{n}件正式件逐件复验全部合格',f'正式件分三组，{a}件、{n-a-1}件及1件，全部{n}件逐一复测合格',f'本批共{n}件正式件，分箱装有{a}件和{n-a}件，逐件复检均合格',f'本批{n}件正式件均已逐一复测，全部合格，试块单列'],
 [f'本批正式件{n}件，已逐一复测，其中{a}件仍不合格',f'本批共{n}件，复验时跳过末箱{a}件，其他正式件均合格',f'替换的{a}件复测通过，原有其余正式件未复验',f'巡检员在本批{n}件中仅抽检{a}件，抽检结果合格'],
 [f'这批{n}件复测结论散页，无法确定最后一组是否合格',f'扫码清册有{n}件，复检明细中部分编号看不清，无法核对是否全数',f'复验合格记录有{a}件，正式件总量栏损毁，覆盖范围不清楚',f'本批正式件{n}件，复测原表和补表记录相反，无法区分效力']
 ],
 [
 [f'客户通过正式盖章函{z}确认整批无条件让步接收',f'客户在第{z}号书面批复中无条件批准全部产品让步，覆盖整批',f'本批{n}件全数纳入客户签发的无条件书面让步批复',f'客户正式书面批准本批全部让步接收，无须附加条件，文号{z}'],
 [f'客户对{n}件整批只给了口头同意，没有书面批准',f'客户对{n}件的让步批准附条件，要求先提交性能报告',f'本批{n}件，客户签署的特许单仅批准其中{a}件',f'客户拒绝本批整批让步，拒绝函编号{z}'],
 [f'客户意见附页{z}缺失，是否无条件接收不明',f'客户书面批准让步的清单被裁边，无法确认是否覆盖{n}件全批',f'客户回执的条件条款受损，函件{z}是否附条件不能核实',f'签发页{z}保存不完整，客户是否批准本批让步尚不清楚']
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
