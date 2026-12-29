"""Separate coordination from blame only for a complete and unambiguous D1 instruction."""
import re
from adjudicate8 import prompt,audit_group as first
TEAM='(?:班长|工艺组|质检组|工程师|检验员|工艺工程师|质量主管|技术员|当班人员|操作员|计量室|班组长|质量工程师)'
TASK='(?:安排|组织|请|协调)?'+TEAM+'?(?:补录|复读|核对|复核|记录|复测|复查|收集|整理|比对)(?:交接记录|读数|量具编号|首检记录|现场记录|材料|原件|工单|记录)?'
ASSIGN=re.compile('由'+TEAM+'(?:牵头|协调|组织|负责)[，,]?'+TASK+'[。.]?')
def audit_group(group,call):
    out=first(group,call)
    for doc,v in zip(group,out):
        if not v['block'] or 1 not in v['block']:continue
        if any(1 in v[k] for k in ('flags','executed','assertions','evidence')):continue
        if ASSIGN.fullmatch(doc['draft'][0].strip()):
            v['block'].remove(1)
            v['advisory']=sorted(set([1]+v['advisory']))
            v['needsHuman']=True
    return out
