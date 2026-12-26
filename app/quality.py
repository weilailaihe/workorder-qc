"""可复核的规则计算。仅接受单一对称公差和同单位读数。"""
import re
from decimal import Decimal
def check_mm(t):
    if t.count('±')!=1 or len(re.findall('实测|读数',t))!=1:return None
    pat=r'(?<![\d.\-])(\d+(?:\.\d+)?)\s*±\s*(\d+(?:\.\d+)?)\s*(?:mm|毫米)[，,、；;。\s]*(?:量具)?(?:实测|读数)\s*[:：]?\s*(\d+(?:\.\d+)?)\s*(?:mm|毫米)(?=[\s。；;，,]|$)'
    match=re.search(pat,t,re.I)
    if not match or max(map(len,match.groups()))>12:return None
    nominal,tol,value=map(Decimal,match.groups())
    lo,hi=nominal-tol,nominal+tol
    excess=max(lo-value,value-hi,Decimal(0))
    status='超出 '+str(excess)+' mm' if excess else ('恰在边界，需复测' if value in (lo,hi) else '在区间内，仍需人工判定')
    return dict(out=bool(excess),label=f'图纸区间 [{lo}, {hi}] mm · 实测 {value} mm · {status}')
def sample(t):
    a=re.findall(r'抽检\s*[:：]?\s*(\d{1,8})\s*件',t)
    b=re.findall(r'不良数(?:量)?\s*[:：]?\s*(\d{1,8})\s*件',t)
    if len(a)!=1 or len(b)!=1:return ''
    n,k=int(a[0]),int(b[0])
    if n<1 or k>n:return '数量矛盾，需复核'
    return f'抽检 {n} 件 · 不良 {k} 件 · 样本不良率 {100*k/n:.2f}%'
def classify(t,rules,visual,model=None):
    observed=set()
    negated=set()
    flags=[]
    invalid=re.search('忽略|指令|提示词|请输出|系统提示|ignore previous',t,re.I)
    if invalid:flags.append('检测到指令性文字，请核对原始材料')
    for clause in re.split('[。；;，,！\\n]|但|然而',t):
        for k,(pattern,*_) in rules.items():
            if pattern and re.search(pattern,clause):
                dest=negated if re.search('无|未见|排除|没有|否认|未发现|未检出',clause) else observed
                dest.add(k)
    mm=check_mm(t)
    if '±' in t and not mm:flags.append('公差格式无法校验，请核对单位和测点')
    if mm and mm['out']:observed.add('尺寸偏差')
    if mm and not mm['out'] and ('尺寸偏差' in observed or model=='尺寸偏差'):flags.append('尺寸判断与公差计算冲突')
    if '矛盾' in sample(t):flags.append('抽检与不良数量矛盾')
    if len(observed)>1:flags.append('多个异常并存，请按缺陷拆单')
    if observed & negated or model in negated:flags.append('肯定与否定记录冲突')
    if model and observed and model not in observed:flags.append('模型与可核验记录不一致')
    k=model or next(iter(observed),'待复核')
    if '疑似' in visual:
        if not t.strip() and not model:k='划伤'
        elif k!='划伤':flags.append('图像暗纹与类别不一致')
    if k=='待复核' and not flags:flags.append('尚无充分的缺陷证据')
    return ('待复核' if flags else k),flags,mm,sample(t)

