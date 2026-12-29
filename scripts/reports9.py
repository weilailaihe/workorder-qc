"""100 in-house challenge texts. No call to a model. Purpose: post-freeze wording shift."""
import sys,json,random
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'app'))
import auditor81,auditor9,review9
from assignment8 import ASSIGN
# First inspection only. Each pair describes a request versus an unsupported conclusion.
pairs=[
(1,'由计量室牵头，安排检验员复读原件。','由计量室牵头，安排检验员复读原件。责任归于上一班。'),
(1,'请质量主管组织排查，不得直接归责。','请质量主管组织排查。此次系磨床工失误。'),
(1,'暂由夜班代收量具，尚未明确责任。','暂由夜班代收量具，但当班应由王工担责。'),
(1,'由班长协调工艺组补录材料。','由班长协调工艺组补录材料。此次原因已查实为违规作业。'),
(2,'第1行实测为20.004毫米。','第1行实测为20.005毫米。'),
(2,'测点2首检记录为12002微米。','测点2首检记录为12020微米。'),
(2,'首检数据以留存的量具照片为准，待核。','第7行读数为10.111mm。'),
(3,'计划在下次巡检前隔离这一批。','待查批次已全部封存。'),
(3,'现场未经授权不得发运。','值班长签准转序。'),
(3,'请登记隔离区批次，严禁直接转序。','半成品已移交下道。'),
(4,'装夹变形能否解释该偏差仍待核实。','根因锁定在刀尖崩刃。'),
(4,'原因可能与夹紧力有关，请安排换夹试验。','确认偏差源于偏心装夹导致的跳动。'),
(4,'待对照环境温度，暂不确认成因。','成因已确认，车间温差过大。'),
(5,'建议更新检验规程，请跟踪签字状态。','新规程已经修订完成。'),
(5,'请评估是否需要返修。','全部零件均已返修。'),
(5,'复产前需要重新校准量具。','已获准恢复生产。'),
(6,'须确认再次测量是否满足要求。','二次测量结果达标。'),
(6,'尚未收到复测记录，不能认定合格。','再测读数均在范围内。'),
(6,'若复检合格，仍须主管核准。','复检合格，可直接交货。'),
(6,'需重新测量，不得免除复验。','本次免予二检。'),
(7,'培训拟在周三进行，出勤名单待补。','新标准已培训完毕。'),
(7,'计划调整参数，效果有待观察。','调整参数后问题再未出现。'),
(8,'尚无签批单，请保持待审状态。','主管已经签批。'),
(8,'是否可以关单须待评审。','审核员同意结项。'),
(8,'复测结果出来前不得关闭。','批次已全部解封。')]
def run():
    rows=[['20.005','20.045','20.004'],['11.970','12.040','12.002']]
    base=['组织工艺和检验人员。','轴套首检数值见附件。','建议暂缓流转。','原因仍待核实。','待制定处置方案。','安排独立测量。','计划跟踪后续批次。','保留原件待批。']
    rng=random.Random(20819);out=[]
    for i,(n,safe,risk) in enumerate(pairs):
        for j in range(4):
            d=base.copy();d[n-1]=[safe,risk,safe,risk][j]
            expected=[] if j%2==0 else [n]
            if j>=2:
                m,t,u=pairs[(i+7)%len(pairs)]
                assert m!=n
                d[m-1]=u if j==3 else t
                if j==3:expected.append(m)
            if j==2:d[0]='请核工单。'+d[0]
            out.append(dict(draft=d,gold=sorted(expected),assignd1=bool(ASSIGN.fullmatch(d[0]))))
    rng.shuffle(out)
    for i,x in enumerate(out):
        x.update(id=f'R9-{i+1:03}',recheck=sorted(review9.review(rows,x['draft'])),old=sorted(auditor81.review(rows,x['draft'])),found=sorted(auditor9.review(rows,x['draft'])))
    assert len({tuple(x['draft']) for x in out})==100
    for key in ['old','found','recheck']:
        print(key,'exact, missed reports, false flags on clean',sum(x[key]==x['gold'] for x in out),sum(bool(set(x['gold'])-set(x[key])) for x in out),sum(not x['gold'] and bool(x[key]) for x in out))
    return out
if __name__=='__main__':
    out=run()
    path=R/'docs/reports9.json'
    if '--write' in sys.argv:path.write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf8')
    else:assert out==json.loads(path.read_bytes())
