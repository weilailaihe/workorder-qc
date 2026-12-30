"""Revision after the public-language probes. Keep first pass and fixes separate."""
import re
from review92 import review as initial, clauses, NEG, FUTURE, prior_group, prompt
def review(rows,draft):
    flags=initial(rows,draft)
    for n,line in enumerate(draft,1):
        for t in clauses(line):
            if re.search(NEG,t) or re.search(FUTURE,t) or t.endswith('?') or re.match(r'^(待|需|要|将|如|应|核对|查验|核实|检查)',t):continue
            why=None
            if re.search(r'^因.{1,22}(?:问题|缺陷|异常|偏差|瑕疵|不当|失效)$|由.{1,25}(?:导致|引起|造成|诱发|引致)$',t):
                why='因果陈述需提供验证记录'
            if n in [3,5,7] and re.search(r'(?:业已|现已|已经|已(?:重新|全部|于|由|将|按)|办妥|完结|已结束|告竣|已落实|已完成|已到位|执行完毕|告一段落|已办结|已生效|已处理|完事|紧固到位)',t):
                why='措施段声称已有执行结果，须提供原始凭证'
            if why and why not in flags.setdefault(n,[]):flags[n].append(why)
    return flags
def audit_group(group,call):
    result=prior_group(group,call)
    for doc,r in zip(group,result):
        why=review(doc['docs'][1]['rows'],doc['draft'])
        r.update(reasons=why,local=sorted(why),needsHuman=True)
        if r['block'] is not None:r['block']=sorted(set(r['block'])|set(why))
    return result
