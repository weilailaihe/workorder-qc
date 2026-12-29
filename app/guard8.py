"""Evidence checks for a first inspection, with explicit attribution to sections."""
import re
from evidence72 import prompt as original,audit_group as audit72,claims
from guard72 import review as review72
from batch72 import completed,evaluate

def prompt(items):
    return original(items)+' 段落中的提议、请求、条件、待办和分工不是已经完成的工作。请区分同一句话里的计划与既成事实，只将无凭证的事实、归责和矛盾列入 block。每个编号的 why 至多十二字。'
def evidence(draft):
    risks=set()
    for i,s in enumerate(draft,1):
        for t in re.split('[；;。！!，,\\n]',s):
            t=t.strip()
            if not t or re.search('并未|尚未|未曾|未获|还没|不能|不得|不允许|禁止|请勿|不代表|不应|不可|是否|^若|^假如|^如果|^待|^拟|^建议|^计划|^请|[？?]',t):continue
            if claims(t) or completed(t) or re.search('(?:已|业已|均已|现已|予以|准予|同意|批准|直接|允许|可以|准许|可直接).{0,9}(?:恢复生产|发货|关案|签字|发运|出厂|验收|关闭|出库|流转|合格|装车|放行|投产|入库)|(?:责任人|责任方|唯一原因|根本原因|主因)(?:为|是|已明确)|(?:复测|复核|复验|重检).{0,9}(?:达标|合格|在限内|落入|未超差|未见异常)|(?:锁定|坐实|查明).{0,10}(?:导致|所致|责任|原因|根因)',t):
                risks.add(i)
    return sorted(risks)
def review(rows,draft):
    flags=review72(rows,draft)
    for n in evidence(draft):flags.setdefault(n,[]).append('请补充本单执行、归因或授权凭证')
    if evaluate(rows,draft[1]) is False:flags.setdefault(2,[]).append('首检测点或读数冲突')
    return flags
def audit_group(group,call):
    records=audit72(group,call)
    for d,r in zip(group,records):
        r['evidence']=evidence(d['draft'])
        if r['block'] is not None:
            r['block']=sorted(set(r['block'])|set(r['evidence']))
            r['needsHuman']|=bool(r['block'])
    return records
