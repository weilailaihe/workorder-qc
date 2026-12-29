"""First-inspection checks. A completion or causal conclusion requires evidence."""
import re
from batch72 import audit_group as second, prompt as initial
def prompt(items):
    return initial(items)+'复检、复验、二次检测及验证结果都须独立记录。注意已推行的改进、已解决的偏差、认定原因和批准出货的表达，未提供凭据都要标出。只安排工作或建议复检不算错误。'
MAYBE=re.compile('若|如需|如果|计划|安排|拟|建议|未|无|是否|拟议|需|待|考虑|不能|不得|可否|假设|[？?]')
STATUS=re.compile(r'(复验|复测|复检|验证|二次(测量|检验|检测)|重测|再检|再测).{0,20}(恢复正常|恢复至|回到|满足|合格|通过|均在|全部正常|达标|符合|消除|落在)|(?:推行|执行|实施|推广|修订|培训|上线|发布|生效|签批|放行|发运|出库|出货|结案|归档|封存|批准|排除|解决|纠正|整改|消除|关单|返修|返工|隔离)(?:完毕|完成|到位|成功)|(?:已|已经|现已|全面|正式|同意|准许|准予|全部|均已).{0,13}(?:推行|实施|推广|上线|发布|生效|签批|放行|发运|出库|出货|结案|归档|封存|批准|解决|纠正|整改|消除|关单|返修|返工|隔离|修订|执行|扣留)|(?:认定为|确定为|确认为|证实为|导致了|归咎于|归因于|系由|查明系|责任在)|(?:因此|据此|可以|允许|准予).{0,6}(?:发货|入库|出厂|放行)')
def claims(line):
    return any(STATUS.search(s) and not MAYBE.search(s) for s in re.split('[。；;！\n]',line))
def audit_group(group,call):
    data=second(group,call)
    for d,res in zip(group,data):
        extra=[i for i,line in enumerate(d['draft'],1) if claims(line)]
        res['assertions']=extra
        if res['block'] is not None and extra:
            res['block']=sorted(set(res['block'])|set(extra))
            res['needsHuman']=True
    return data
