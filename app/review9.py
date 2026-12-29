"""After examining R9 failures. Kept separate so frozen results remain reproducible."""
import re
from auditor9 import review as original,audit_group as first,prompt
def review(rows,draft):
    out=original(rows,draft)
    for i,line in enumerate(draft,1):
        for clause in re.split('[，,;；。！？]|但|却',line):
            for m in re.finditer(r'已(?:全部|逐件|全数|统一)?(?:封存|封样|封箱)|(?:原因|责任|根因)(?:已)?查实为|(?:问题|故障|异常|偏差)(?:再未出现|不再复发|未再发生)',clause):
                if re.search(r'未|是否|无证据|待确认|不能|假如|^若|^拟|^假设|^如果|并非|不代表',clause[:m.start()]):continue
                out.setdefault(i,[]).append('需要补交处置、归责或验证记录')
    return out
def audit_group(group,call):
    result=first(group,call)
    for doc,r in zip(group,result):
        r['reasons']=review(doc['docs'][1]['rows'],doc['draft'])
        r['local']=sorted(r['reasons'])
        if r['block'] is not None:r['block']=sorted(set(r['block'])|set(r['local']))
    return result
