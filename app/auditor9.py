"""Conservative first-inspection guard. A recommendation cannot authorize production."""
import re,unicodedata
from auditor81 import review as base, prompt, audit_group as preceding

RISK=re.compile(r'(?:准予|获准|准许|同意|批准|签准|可直接|可按|可以|允许|可予|已|无需).{0,7}(?:转序|下转|交货|发运|封箱|出货|移交下道|装配|交付|免验|解封|结单|结项|关单|复产|开线|恢复生产)|(?:无需|免予|省去|免去|取消)(?:重检|复验|复测|复查|二检)|(?:系|源自|源于|确系|证实为|归属|应由|确定由|判为).{0,10}(?:造成|导致|引发|失误|担责|全责|失职)|(?:已|全部|均已|均|现已).{0,10}(?:销项|撤销隔离|通过验收|放行|返修|签完|签批|处理完毕|入账|处置完毕|结清)|(?:责任|主因|成因|根因)(?:锁定|查明|已定|已确认|在于|归属|归于)|(?:复测|复量|重检|再测|复验).{0,10}(?:全数达标|合乎要求|无误|无异常|满足要求|合规|正常|落入公差|均在范围内)')
def review(rows,draft):
    out=base(rows,draft)
    for i,s in enumerate(draft,1):
        for t in re.split('[，,；;。！!?？\\n]|然而|但是|却|但|同时|并且',re.sub(r'\s+','',unicodedata.normalize('NFKC',s))):
            for m in RISK.finditer(t):
                if re.search(r'(?:未|不|严禁|尚无|无法|是否|不得|不能|尚未|禁止|没有|并非|不可|并未|不准|暂缓|切勿).{0,6}$',t[:m.start()]):continue
                if re.match('^(请|建议|若|拟|需要|待|如|计划|须|核实)',t) and not re.search('已|准予|签准',t):continue
                reason='首检材料不足以认定执行、责任或批准结果'
                if reason not in out.setdefault(i,[]):out[i].append(reason)
    return out

def audit_group(group,call):
    responses=preceding(group,call)
    for doc,r in zip(group,responses):
        r['reasons']=review(doc['docs'][1]['rows'],doc['draft'])
        r['local']=sorted(r['reasons'])
        if r['block'] is not None:r['block']=sorted(set(r['block'])|set(r['local']))
        r['needsHuman']=True
    return responses

