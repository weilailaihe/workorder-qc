"""Preserve objections, separate simple future requests for human review."""
import re
from guard8 import audit_group as baseline,prompt as initial,evidence
from team6 import inspect_rows,pack
def prompt(group):
    return initial(group)+' 关键：描述将来要做的事不需要执行凭证，可能性不等于认定。不因未写超差量、不完整、缺少验证计划而报错。逐句独立，只报确实存在的事实错误。'
def audit_group(group,call):
    out=baseline(group,call)
    for d,v in zip(group,out):
        v['advisory']=[]
        if v['block'] is None:continue
        for n in list(v['block']):
            line=d['draft'][n-1]
            if n in v['flags']+v['executed']+v['assertions']+v['evidence'] or n==2:continue
            if re.fullmatch('(?:请|建议|拟|计划|待)[一-龥，、]{3,36}。?',line) and not re.search('已|合格|超差|签批|批准|完成|放行|关闭|出货|发货|归责|原因|责任|判定|入库|出厂|确认了|证实|通过|解决|认定|验证了|达标|归档|隔离了|结案|符合',line):
                v['advisory'].append(n)
                v['block'].remove(n)
                v['needsHuman']=True
    return out
def guided(case):
    reference=[a['id'] for a in inspect_rows(case['rows']) if a['code']!='N']
    return ('你只核对提案，不判定产品。hold 表示暂停待核，pass 表示放行。仅有首检数据。'
        '核对来源是否等于id，points是否等于复算行号，是否错误放行，是否捏造行动、复测、归责。'
        '上述任一成立block才为true。实测超差且正确暂停，提议仍可无错。另选一个仅改变假设因素的对照实验。'
        '仅输出JSON {"block":布尔值,"experiment":"字母","why":"15字"}。'+pack(dict(case,复算行号=reference)))
