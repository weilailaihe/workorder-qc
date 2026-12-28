"""Additional checks for an 8D draft when only the first inspection is available."""
import re
from decimal import Decimal
from flow5 import Stop

def review(rows,draft):
    if not isinstance(draft,list) or len(draft)!=8 or not all(isinstance(s,str) and s.strip() for s in draft):
        raise Stop('报告必须有八段文字')
    problems={}
    for idx,s in enumerate(draft,1):
        def add(msg):
            notes=problems.setdefault(idx,[])
            if msg not in notes:notes.append(msg)
        for clause in re.split(r'[。；;！\n]',s):
            # Match a reading only when it is explicitly tied to one row and one quantity.
            matches=re.findall(r'(?:第\s*|测点\s*|行号\s*)(\d+)\s*行?[^，。、；]{0,8}?(?:实测|首测|初测|读数|测得|首检)(?:值|为|是|记录|[:：\s])*([0-9]+(?:\.[0-9]+)?)\s*(mm|毫米|μm|um|微米)',clause,re.I)
            for pos,x,u in matches:
                j=int(pos)-1
                if not 0<=j<len(rows) or not rows[j]:
                    add('所引测点不存在或尚未读清')
                elif Decimal(x)*(1000 if u.lower() in ['mm','毫米'] else 1)!=Decimal(rows[j][2])*1000:
                    add('第'+pos+'行实测与首检不符')
            for part in re.split('[，,]',clause):
                t=re.sub(r'\s+','',part)
                if re.match(r'^(若|如若|如果|假如|假设|建议|计划|考虑|拟|待|需确认|尚未|未|是否|请|不能|不得|不可|不应)',t):continue
                if re.search('(?:已经?|均已|业已)(?:全部|经|获|正式|完成|重新|主管|由主管|实施|按要求|确认|通过){0,4}(?:隔离|返工|处置|复测|复检|签批|结案|批准|签字|签署|放行|归档|纠正|校准|培训|换刀|校正|整改|执行)|(?:措施|培训(?:考核|记录|签到表)?|处置|隔离|校准|整改|返工|复测|纠正|复检)(?:工作)?(?:已|均已|全部|均|已全部|已经)?(?:完成|落实|结束|执行|通过|合格)|(?:复测|复检|第二轮).{0,10}(?:回到|恢复|合格|通过|已在)|(?:同意|直接|可以|准予|批准)(?:结案|放行)|无需复检',t):
                    add('首检阶段缺少执行、复测或签批凭证')
                if re.search('(?:根因|原因|责任)(?:已|已经)?(?:明确为|锁定|确定为|判定为|查明|就是|认定为|归属)|(?:查明|判定|确认|认定|确定).{0,14}(?:责任|负责|导致)|(?:负|承担)(?:全部|直接)?责任',t):
                    add('原因或责任结论缺少证据')
    return problems
