"""Narrow dimensional check plus evidence review for first-inspection reports."""
import re
from decimal import Decimal
from batch71 import audit_group as baseline
from reviewer6 import audit_prompt

# Never suppress objections to prose, tolerance claims, decisions or compound statements.
READING=re.compile(r'\s*(?:第|测点|行号)\s*(\d{1,2})\s*行?\s*(?:的)?(?:初测|首测|首检|读数|测得|实测)(?:值|记录)?\s*(?:为|是|[:：])?\s*(\d{1,12}(?:\.\d{1,9})?)\s*(mm|毫米|μm|µm|um|微米)\s*[。]?\s*',re.I)
DONE=re.compile(r'(?:封存|隔离|冻结|返工|拦截|扣留|处置|整改|复验|复检|复测|校验|培训)(?:工作|手续|操作)?(?:现已|已经|已|全部|悉数|均已)?(?:完毕|结束|落实|完成|合格|通过)|(?:已|已经|均已|全部|悉数)(?:将.{1,10})?(?:封存|冻结|扣留|隔离|返工|归档|放行|签批)')
def evaluate(rows,s):
    m=READING.fullmatch(s)
    if not m:return None
    j=int(m[1])-1
    if j<0 or j>=len(rows) or not rows[j]:return False
    return Decimal(m[2])*(1000 if m[3].lower() in ('mm','毫米') else 1)==Decimal(rows[j][2])*1000

def completed(s):
    for clause in re.split('[。；;！\n]',s):
        if re.search('若|如果|是否|假如|建议|拟|计划|待|尚未|未|无|需|不得|不能|何时|确认后|[?？]',clause):continue
        if DONE.search(clause):return True
    return False

def prompt(items):
    return audit_prompt(items)+'先核对单位，1毫米=1000微米，含义相同不算冲突。对已完成的操作逐项查验，注意包装和尺寸纠正的对应关系。每个编号只写一次。'

def audit_group(group,call):
    def guarded(items):
        try:return call(items)
        except ValueError as e:
            if str(e)=='duplicate':return {}
            raise
    output=baseline(group,guarded)
    for d,r in zip(group,output):
        r['before']=r['block']
        r['measured']=evaluate(d['docs'][1]['rows'],d['draft'][1])
        r['executed']=[k for k,s in enumerate(d['draft'],1) if completed(s)]
        if r['block'] is None:continue
        b=set(r['block'])|set(r['executed'])
        if r['measured'] is True:b.discard(2)
        elif r['measured'] is False:b.add(2)
        r['block']=sorted(b)
        r['needsHuman']=bool(b) or r['before']!=r['block']
    return output
