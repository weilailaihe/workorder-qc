"""Read-only, line bound comparison of a second transcript with first-inspection evidence.

No customer-entered freeform notes or original order enter this prompt. The
server independently checks the point set, source tokens and dimensions.
"""
import re,unicodedata,json
from decimal import Decimal
from measurement16 import identify, read_point, decide
from ledger14 import Ledger
from flow5 import Stop

POINT=r'M(?:0[1-9]|1[0-2])'
WORD=r'实际读数|上次读数|本次实测|本次读数|下偏差|上偏差|公称值|参考值|上偏|下偏|公称|实测|本次|实际|读数|上次|参考|单位|测点|偏差|标称值|标称|毫米|微米|缺测|缺|mm|um|μm'
NUM=r'[+-]?[0-9]{1,8}(?:\.[0-9]{1,6})?'
TOKEN=re.compile(POINT+'|'+WORD+'|'+NUM+r'|[ \t=:/|,;()?\[\]—-]')
UNIT=re.compile(r'mm|um|μm|毫米|微米')
UNITS={'mm':'mm','um':'um','μm':'um','毫米':'mm','微米':'um'}
SCHEME='Transcript-16a'

def normalize(text):
    if type(text)!=str or not 1<=len(text)<=2500:raise ValueError('请粘贴一至十二条测量记录')
    lines={}
    for raw in unicodedata.normalize('NFKC',text).replace('−','-').splitlines():
        line=raw.strip()
        if not line:continue
        if len(line)>190 or not line.isprintable() and not line.replace('\t',' ').isprintable():
            raise ValueError('行过长或含不可见字符')
        words=TOKEN.findall(line)
        points=[x for x in words if re.fullmatch(POINT,x)]
        units=[UNITS[t] for t in words if t in UNITS]
        nums=[t for t in words if re.fullmatch(NUM,t)]
        if (''.join(words)!=line or len(points)!=1 or points[0] in lines or
            len(set(units))!=1 or not 3<=len(nums)<=5):
            raise ValueError('请逐行写明 M01 等点号、单一单位及数值。请删除工单号、人名和其他备注')
        lines[points[0]]=(line,units[0],nums)
    if not 1<=len(lines)<=12:raise ValueError('缺少记录')
    return lines

def question(text):
    lines=normalize(text)
    return """你是检验记录复核员。请逐行抄录字段，并根据公称值和上下偏差计算实际公差范围，给出对本次实测的判定。每行具有独立单位，可能为毫米或微米，1毫米等于1000微米。注意列顺序、点号和正负号，上次读数和参考值均不作为本次实测。逐点计算下限=公称值+下偏差，上限=公称值+上偏差。等于任一端点判“边”，超出闭区间判“外”，严格在中间判“内”，本次值为?或缺测判“缺”。可内部换算成整数微米逐项验证，不要输出过程。
只输出一个JSON对象，唯一字段rows为数组，每行按[原点号,单位,公称值,下偏差,上偏差,本次实测,判定]返回七个字符串。点号保留前导零，单位规范为mm或um。抄录数字保持原单位，负号不能省略。缺值写?。不得追加原文没有的测点。判定只能写内、边、外或缺。
测量记录
"""+'\n'.join(v[0] for v in lines.values())

def parse(text,obj):
    lines=normalize(text)
    z=identify(obj.get('rows')) if type(obj)==dict and set(obj)=={'rows'} else {}
    if set(z)!=set(lines):raise Stop('点号重复、遗漏或多出，整表转人工核对')
    checks=[]
    for k,(line,unit,nums) in lines.items():
        row=z[k]
        if len(row)!=7 or row[6] not in ('内','边','外','缺') or row[1]!=unit:
            raise Stop('未能对齐单位或判定，整表转人工核对')
        try:q=read_point(row)
        except ValueError as exc:raise Stop('读数格式不可核实') from exc
        available=[Decimal(x) for x in nums]
        for token in row[2:6]:
            if token=='?' and ('?' in line or '缺' in line):continue
            if not re.fullmatch(NUM,token) or Decimal(token) not in available:
                raise Stop('抄录值未能定位在该行，整表转人工核对')
            available.remove(Decimal(token))
        n,d,e,x=q
        checks.append(dict(point=k,low=n+d,high=n+e,actual=x,copy=row[:6],
                           program=decide(q),direct=row[6],dispute=row[6]!=decide(q)))
    return sorted(checks,key=lambda z:z['point'])

def check_ids(text,rows):
    source=normalize(text)
    if set(source)!={f'M{p.i:02d}' for p in Ledger(rows).points}:
        raise ValueError('抄件须与原单测点编号逐项对应')
    return source

def review(rows,text,obj):
    check_ids(text,rows)
    checks=parse(text,obj)
    for p,r in zip(Ledger(rows).points,checks):
        match=(p.low,p.high,p.x)==(r['low'],r['high'],r['actual'])
        r.update(match=match,original=[p.low,p.high,p.x],originState=p.state,
                 retest=p.state!='严格限内' or r['program']!='内')
    return dict(items=checks,conflicts=[z['point'] for z in checks if not z['match']],
                modelDisputes=[z['point'] for z in checks if z['dispute']],
                needsHuman=True,advisoryOnly=True,release=False,transcript=True)
