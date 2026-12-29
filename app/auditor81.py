"""First-inspection evidence checks. Local findings never stand in for an absent reviewer."""
import re,unicodedata
from decimal import Decimal
from guard8 import review as base
from assignment8 import audit_group as original,prompt
DIM=re.compile(r'(?:第|测点|行号|点位|行)\s*([0-9]{1,3})\s*行?[，,、]?(?:的)?(?:实测|初测|首检|首测|读数|测得)(?:值|记录|测得|读数)?(?:是|为|[:=])?(\d{1,10}(?:\.\d{1,8})?)(mm|cm|[uμ]m|毫米|微米|厘米)',re.I)
RULES=[
 ('处置或交付缺少审批依据',r'(?:获准|批准|准予|同意|允许|可以|即可|直接|准许|授权|允许直接|默认同意|予以).{0,7}(?:交付|出厂|发货|出货|发运|出库|入库|放行|装车|投产|免检|关闭|结案|关单)|(?:免除|无需|不用)(?:复验|复测|复检)|(?:复验|复检|复测)免做'),
 ('没有独立的复测结果',r'(?:复检|复核|复验|复测|二次测量|再次测量|重测|重检|复量).{0,15}(?:达标|合格|在限内|符合|满足|通过|回到|消除|恢复至|落在|未超限)'),
 ('没有执行凭证',r'(?:已经?|现已|均已|业已|业经|完成了|全部).{0,10}(?:返工|封存|批准|签字|隔离|扣留|培训|消除|纠正|修订|上线|实施|归档|更新|解决|生效|入库|交付|出货|发货|放行|装车)|(?:隔离|培训|扣留|整改|复测|封存|返工|修订|签审|复验).{0,7}(?:完毕|完成|结束|生效|落实|通过)'),
 ('未提供根因或归责证据',r'(?:主因|根因|唯一原因|根本原因|责任方|责任人|责任归属|直接原因)(?:已)?(?:定为|确定为|为|是|就是|锁定为)|(?:归因于|归咎于|证实为|责任在于|负(?:直接|全部)?责任|承担(?:直接|全部)?责任|认定.{0,12}责任|已证实.{0,15}引起)')]
RULES=[(k,re.compile(p)) for k,p in RULES]
def findings(rows,draft):
    result={}
    for n,sentence in enumerate(draft,1):
        s=re.sub(r'\s+','',unicodedata.normalize('NFKC',sentence))
        def add(s):
            if s not in result.setdefault(n,[]):result[n].append(s)
        for m in DIM.finditer(s):
            j=int(m[1])-1
            if j<0 or j>=len(rows) or not rows[j]:
                add('所引测点不在首检原件中');continue
            factor={'mm':1000,'毫米':1000,'cm':10000,'厘米':10000}.get(m[3].lower(),1)
            if Decimal(m[2])*factor!=Decimal(rows[j][2])*1000:
                add(f'第{j+1}行原件为 {rows[j][2]} mm，报告写作 {m[2]} {m[3]}')
        for part in re.split(r'[，,；;。！？!?\n]|但是|然而|但|不过|同时|而且',s):
            t=re.sub(r'^(?:【[^】]{1,15}】|D[1-8][:、]?|另|并且|且)+','',part)
            if not t:continue
            for why,rule in RULES:
                for m in rule.finditer(t):
                    prefix=t[:m.start()]
                    if re.search(r'(?:尚未|仍未|未曾|未获|不能|不得|并未|禁止|不应|并非|不可|不代表|没有|是否|拒绝|切勿|严禁|不允许|未能|并不|未).{0,5}$',prefix):continue
                    if re.search('并未|尚未|不得|不代表|未能|不一定|是否|不能',m[0]):continue
                    if re.match('^(?:若|如需|假如|如果|请|待|拟|建议|计划|需|应|假设)',t) and not re.search('已经|现已|已由|业已|已获|均已',t):continue
                    add(why)
    return result
def review(rows,draft):
    out=base(rows,draft)
    for n,why in findings(rows,draft).items():
        out[n]=list(dict.fromkeys(out.get(n,[])+why))
    return out
def audit_group(group,call):
    local=[review(d['docs'][1]['rows'],d['draft']) for d in group]
    answer=original(group,call)
    for reasons,r in zip(local,answer):
        r['local']=sorted(reasons)
        r['reasons']=reasons
        r['complete']=r['block'] is not None
        if r['complete']:r['block']=sorted(set(r['block'])|set(reasons))
        r['needsHuman']=True
    return answer
