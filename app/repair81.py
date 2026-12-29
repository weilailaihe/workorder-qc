"""Only repair schema failures. Never turn an explicit objection into a pass."""
from flow5 import Stop
def text(x):return isinstance(x,str) and bool(x.strip())
def invalid(p,v):
    if not isinstance(v,dict):return True
    if v.get('block') or v.get('reject'):return False
    # Only the final contract, following potentially untrusted notes, identifies the stage.
    idx,stage=max((p.rfind(key),key) for key in ('作为检验员列出缺失证据','作为报告起草人','独立审核。仅标记实际矛盾','作为工程师'))
    if idx<0:return False
    if stage=='作为检验员列出缺失证据':
        return not (text(v.get('check')) and text(v.get('missing')) and isinstance(v.get('refs',[]),list) and all(text(q) for q in v.get('refs',[])))
    if stage=='作为报告起草人':
        a=v.get('draft')
        return not (isinstance(a,list) and len(a)==8 and all(text(x) for x in a))
    if stage=='独立审核。仅标记实际矛盾':
        a=v.get('block')
        if a: return False
        return not (isinstance(a,list) and text(v.get('reason')))
    return False
def guarded(invoke,repairs,m,p,limit=720,image=None):
    a,t=invoke(m,p,limit,image)
    if image is not None or not invalid(p,a):return a,t
    repairs.append(dict(reason='必要字段缺失或结构异常，原回答不可用',trace=t))
    a,t=invoke(m,p+'\n上次输出缺少有效字段。请根据同一原始资料重新作答，仅返回完整 JSON 对象，不得补造原始资料。',limit,image)
    if invalid(p,a):raise Stop('补查仍缺少必要字段，暂停交接')
    return a,t
