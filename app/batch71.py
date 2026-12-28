"""Review a group of first-inspection drafts, retry only missing structured results.
The caller supplies a budgeted reviewer. Business approvals are never performed here.
"""
from guard71 import review
import json
def audit_group(group,call):
    if not 1<=len(group)<=4 or len(set(c['id'] for c in group))!=len(group):raise ValueError('批次编号或大小不正确')
    def valid(block):
        return isinstance(block,list) and all(type(i)==int and 1<=i<=8 for i in block) and len(set(block))==len(block)
    def get(records):
        try:answer=call(records)
        except json.JSONDecodeError:return {}
        return answer if isinstance(answer,dict) else {}
    def read(answer,k):
        d=answer.get(k)
        return d.get('block') if isinstance(d,dict) else None
    flags={c['id']:review(c['docs'][1]['rows'],c['draft']) for c in group}
    first=get(group)
    retry=any(not valid(read(first,c['id'])) for c in group)
    second=get(group[::-1]) if retry else {}
    results=[]
    for c in group:
        k=c['id']
        original=read(first,k)
        missing=not valid(original)
        response=read(second,k) if missing else original
        combined=sorted(set(response)|set(flags[k])) if valid(response) else None
        results.append(dict(id=k,retried=missing,flags=sorted(flags[k]),block=combined,needsHuman=combined is None or bool(combined)))
    return results
