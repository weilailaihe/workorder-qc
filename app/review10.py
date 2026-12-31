"""First-article evidence checker. All numeric comparisons are exact, in micrometres."""
import re
import unicodedata
from decimal import Decimal as D

from review93 import previous, prospective, audit_group as legacy_group, prompt, BATCH
from review92 import TOPICS

DIGITS = '零一二三四五六七八九'
MULT = dict(十=10, 百=100, 千=1000, 万=10000)
CN = r'[零〇一二两三四五六七八九十百千万]+'
UNIT = r'(?:毫米|厘米|微米|mm|cm|[uμ]m)'
NUM = r'\d+(?:\.\d+)?'
SCALE = {'毫米':1000,'mm':1000,'微米':1,'μm':1,'um':1,'cm':10000,'厘米':10000}


def chinese(s):
    s = s.replace('两','二').replace('〇','零')
    if not any(c in MULT for c in s):
        return ''.join(str(DIGITS.index(c)) for c in s)
    total = n = 0
    last = 100000
    for c in s:
        if c in MULT:
            if MULT[c] >= last:
                return s
            last = MULT[c]
            total += (n or 1)*last
            n = 0
        else:
            n = DIGITS.index(c)
    return str(total+n)


def clean(s):
    s = re.sub(r'\s+','',unicodedata.normalize('NFKC',s)).lower()
    s = re.sub('百分之('+CN+')',lambda m:chinese(m[1])+'%',s)
    s = re.sub(r'第('+CN+r')(?=[点行项号、])',lambda m:'第'+chinese(m[1]),s)
    s = re.sub('('+CN+')点([零〇一二三四五六七八九]+)(?='+UNIT+')',
               lambda m:chinese(m[1])+'.'+chinese(m[2]),s)
    return re.sub(CN+'(?='+UNIT+'|件|个点|处|项|%|号点|点位|、|点均|点都)',lambda m:chinese(m[0]),s)


def um(n, unit):
    return D(n)*SCALE[unit]


def fmt(v):
    return format(v.normalize(),'f')+' μm'


REF = re.compile(r'(?:第|测点|点位|行号|m|行|点)(\d{1,4})(?:个?[点行项号])?|(\d{1,3})号点')
LIST = re.compile(r'(?:第|测点|点位|m)(\d{1,3}(?:[点行项]?[、和与及/](?:第|m)?\d{1,3})+)[点行项]?')
REL = re.compile(
    r'(?P<neg>并非|并没有|没有|并未|不是|未曾|未|不|无)?(?:比|较|相对|相较于|距|距离)?'
    r'(?:(?P<bound>[上下]限)(?:还|尚|仍|偏|要|刚好|正好|恰好|多出|少了)?'
    r'(?P<post>多出|少了|高出|超出|高了|低了|低于|高于|高|低|以上|以下|之上|之下|多|少|差|相差|相距|持平|齐平|相等|压线)'
    r'|(?P<pre>贴着|处于|超过|超出|超越|越过|突破|高于|大于|多于|高出|超|低于|小于|低过|低出|不足|跌破|少于|低|等于|触及|触碰|触|落在|踩在|卡在|压在|位于|达到|贴在|正好在|恰在|恰为|与)'
    r'(?P<side>[上下]限)(?:相等|齐平|持平|一致)?|(?P<short>上越限|下越限|上超差|下超差))'
    r'(?:了|达|约为|为|整|:)?(?:(?P<num>'+NUM+')(?P<unit>'+UNIT+'))?')
VALUE = re.compile(r'(上限|下限|实测|读数|测得|测量值|实际值|实际为|首检值|首测值|结果|初测|记录值|测值)(?:尺寸|值|数据|为|是|约|:|=)*('+NUM+')('+UNIT+')')
STATE = re.compile(r'(?P<neg>并非|并没有|没有|并未|不是|未曾|未|无|不)?(?:已|发生|出现|处于|落在|位于|仍在|在)?'
    r'(?:(?P<outside>跑出公差带|越出公差带|偏离公差带|超出公差带?|公差带?外|越界|越限|超限|超差|超标|不合格|出界)'
    r'|(?P<edge>触限|压线|踩线|卡线|触边|贴边|恰在边界)'
    r'|(?P<inside>限内|公差带?(?:以?内|里|中)|合格区间|区间内|范围内|两限之间|合格))')
SCOPE = re.compile(r'本批|这批|整批|同批|全批|该批|批量|批次|批内|退货|退回|客诉|客户|顾客|全检|抽检|不良率|合格率|报废率|缺陷率|超差率|抽样|批货')
FUTURE = re.compile(r'建议|请|是否|核实后|若(?!干)|假如|计划|拟|可能|如果|疑似|尚待|有待|待核|待查|待确认|待验证|待复|须|不得|应当|禁止|假设|预计|目标|无法|不能|无证据|尚无|尚未确认|未确认|暂无|不代表|不支持|尚不|等待|安排|待补|缺少|^待|^需|^应|^将|^核实|^查验|^检查')
OTHER = re.compile(r'同样|相同|一样|亦然|同上|也是如此|情况一致|同理|亦是如此|也如此')
ALL = re.compile(r'全部测点|各(?:点|项|尺寸|测点)|全数|所有|每个|首件合格|(?:均|都)(?:在|为|处于)?(?:限内|合格|超差|越限|公差内)')
HI = re.compile('超|高|以上|之上|多|大于|越过|突破')
LO = re.compile('低|以下|之下|少|小于|不足|跌破')


def evaluate(rows, line, section):
    """Resolve references inside one D section only. A new subject breaks continuity."""
    facts = []
    summary = re.fullmatch(r'需核查行([0-9,]*)[,，]逐行判定见原始记录。?',clean(line))
    if summary:
        expected = ','.join(str(i) for i,(lo,hi,x) in enumerate(rows,1) if not D(lo)<D(x)<D(hi))
        return [dict(section=section,quote=line,point='',source='首检原表全部行',field='触限及越限行号',
                     claim=summary[1],actual=expected or '无',verdict='相符' if expected==summary[1] else '矛盾或缺证')]
    current = []
    mentioned = set()
    pair = []
    recent = []
    for raw in re.split(r'[，,。;；!！\n]|但是|然而|不过|但|却|同时|并且|(?=且已)',line):
        t = clean(raw)
        if not t:
            continue
        def add(i, kind, claim, actual, ok, **more):
            facts.append(dict(section=section, quote=raw, point=f'M{i:02}' if i else '',
                              source=f'首检原表第{i}行' if i and 1<=i<=len(rows) else '仅有首检原表',
                              field=kind, claim=claim, actual=actual,
                              verdict='人工核查' if ok is None else '相符' if ok else '矛盾或缺证', **more))
        if t.endswith('?') or FUTURE.search(t) or re.search('^尚未取得|^见.+实测结果|^按.+记录修正', t):
            current, recent, pair = [], [], []
            continue
        if re.search('(?:整批|全批|本批|同批|该批|这批)',t) and re.search('无异常|质量稳定|均达标|均符合|零不良|没有不良|无一不良|无缺陷|全部达标|未见异常|良率|不良占比',t):
            add(None,'批次统计',t,'缺批次明细和统计分母',False)
            current, recent = [], []
            continue
        if section!=2 and not (REF.search(t) or SCOPE.search(t) or BATCH.search(t)):
            continue
        if (BATCH.search(t) or SCOPE.search(t) and re.search(
                r'\d+(?:\.\d+)?%|\d+件|全数|无不良|未见不良|合格|零缺陷|无超差|未发现不良|均|已|出现|发生|确认|被退|投诉|退回|反馈|索赔|客诉|退货',t)):
            if not re.search(r'未收到|未见(?!不良)|未获|尚未|没有证据|无记录|无凭证|待定|不明',t):
                add(None,'批次或客诉',t,'缺批号、分母、抽检或客诉原件',False)
            current, recent = [], []
            continue
        if re.search(r'复测|复检|复验|二检|重测',t):
            current, recent = [], []
            continue
        group = LIST.search(t)
        chunks = [t] if group else re.split(r'(?=(?:第|测点|点位|行号|m)\d)',t)
        for chunk in filter(None,chunks):
            ref = REF.search(chunk)
            if group:
                current = list(map(int,re.findall(r'\d+',group[1])))
                pair = current[:] if len(current)==2 else []
            elif ref:
                pair = []
                current = [int(ref[1] or ref[2])]
            elif re.search('其余|其他测点|剩余',chunk):
                current = [i for i in range(1,len(rows)+1) if i not in mentioned]
            elif re.search(r'^(?:首件|当前|本单)?(?:无|未见|没有)超差$',chunk):
                current = list(range(1,len(rows)+1))
                chunk = '无超差'
            elif ALL.search(chunk) and not re.search(UNIT,chunk) and not group and not (len(current)>1 and '均' in chunk):
                current = list(range(1,len(rows)+1))
            elif len(rows)>1 and re.search(UNIT,chunk) and not re.match('^(?:该点|该测点|此点|它|其|前者|后者|超|低|高|小|等|比|较|与|距|偏|读数|实测|测得|上限|下限)',chunk):
                current = []
            if ref or group:
                mentioned.update(current)
            if '前者' in chunk or '后者' in chunk:
                current = [pair[0 if '前者' in chunk else -1]] if pair else []
            checks = []
            residual = list(chunk)
            for rx in (REL, VALUE, STATE):
                for m in rx.finditer(''.join(residual)):
                    if rx==REL and m['pre']=='与' and not m[0].endswith(('持平','齐平','一致','相等')):
                        continue
                    if rx==REL and m['pre'] in ('位于','落在','处于') and chunk[m.end():].startswith(('以','之')):
                        continue
                    checks.append((rx,m))
                    residual[m.start():m.end()] = [' ']*len(m[0])
            copied = not checks and OTHER.search(chunk)
            if copied:
                checks = recent
            if not checks:
                if ref and not 1<=current[0]<=len(rows):
                    add(current[0],'测点引用',chunk,'超出原表范围',False)
                if group and chunk[group.end():] in ('','中'):
                    continue
                if copied or (ref and chunk[ref.end():] and chunk[ref.end():] not in ['处','的']) or (
                        section==2 and not re.fullmatch('首检|首件|测量|问题描述|暂无异常|情况说明',chunk) and not ref and not (REF.search(t) and chunk==chunks[0] and not re.search(r'\d|上限|下限',chunk))):
                    add(None,'语义或指代',chunk,'无法可靠定位或解释，请核原句',None)
                if not ref or chunk[ref.end():]:
                    recent, current = [], []
                continue
            if not copied:
                recent = checks if len(current)<=1 else []
            targets = current or ([1] if len(rows)==1 else [])
            if copied and len(checks)>1:
                checks = [z for z in checks if z[0]!=VALUE]
            if not checks or not targets or ('前者' in chunk and '后者' in chunk) or re.search(r'分别|至少|至多|不足[0-9]|以内|左右|不超过[0-9]|不低于[0-9]|多于[0-9]|不到[0-9]|超过[0-9]|依次|两者之一|大约|约为|接近|并非未|并非不|不是没有',chunk):
                add(None,'语义或指代',chunk,'缺少唯一对应关系或精确值',None)
                recent = []
                continue
            rest = ''.join(residual)
            if re.search(r'\d+(?:\.\d+)?'+UNIT+r'|[高低差超]\d|\d+(?:\.\d+)?(?:丝|英寸|寸|纳米|mil|nm|in)|\d+\.\d+|\s+\d+\s*$',rest):
                add(None,'数值',chunk,'存在未绑定或单位不明的量值',None)
                recent = []
            for i in targets:
                if not 1<=i<=len(rows):
                    add(i,'测点引用',str(i),'超出原表范围',False)
                    continue
                a,b,x = [D(v)*1000 for v in rows[i-1][:3]]
                state = 'outside' if x<a or x>b else 'edge' if x in (a,b) else 'inside'
                for rx,m in checks:
                    if rx==VALUE:
                        field = m[1]
                        act = {'上限':b,'下限':a}.get(field,x)
                        val = um(m[2],m[3])
                        add(i,field,fmt(val),fmt(act),val==act)
                    elif rx==STATE:
                        right = state==m.lastgroup
                        add(i,'区间',m[0],dict(outside='越限',edge='触限',inside='严格限内')[state],
                            not right if m['neg'] else right)
                    else:
                        bound = m['bound'] or m['side'] or m['short'][0]+'限'
                        op = m['post'] or m['pre'] or m['short']
                        delta = x-(b if bound=='上限' else a)
                        direction = ('高于' if op.startswith('上') else '低于') if m['short'] else (
                            '高于' if HI.search(op) else '低于' if LO.search(op) else '相距' if '差' in op or '距' in op else '等于')
                        value = um(m['num'],m['unit']) if m['num'] else None
                        ok = {'高于':delta>0,'低于':delta<0,'等于':delta==0,'相距':True}[direction]
                        if direction=='相距' and value is None:
                            add(i,bound,m[0],'缺少差值',None)
                            continue
                        if value==x-delta and value!=abs(delta) and m['pre']:
                            explicit = any(f['point']==f'M{i:02}' and f['field'] in ('实测','读数','测得','首检值') and f['verdict']=='相符' for f in facts)
                            if explicit and m['pre'] in ('超出','超过','低于','高于'):
                                add(i,bound,fmt(value),fmt(x-delta),True,interpretation='已引实测值，按所引限值核对')
                            else:
                                add(i,bound,m[0],'数值等于图纸限值，需区分所引限值与差值',None)
                            value = None
                        ok = ok and (value is None or value==abs(delta))
                        actual = '高于' if delta>0 else '低于' if delta<0 else '等于'
                        add(i,bound,m[0],actual+bound+fmt(abs(delta)),not ok if m['neg'] else ok,
                            direction=direction, negated=bool(m['neg']), claimedUm=format(value.normalize(),'f') if value is not None else None,
                            deltaUm=int(delta), measuredUm=int(x), boundUm=int(x-delta))
    return facts


def analyze(rows,draft):
    if not isinstance(draft,list) or len(draft)!=8 or any(not isinstance(s,str) or not s.strip() or len(s)>350 for s in draft):
        raise ValueError('需提供八段非空草稿，每段至多350字符')
    flags = previous(rows,prospective(draft))
    facts = []
    for n,line in enumerate(draft,1):
        items = evaluate(rows,line,n)
        if not items and n in (3,4,5,6,7,8) and not FUTURE.search(line) and not re.search(r'未|无|不|否|待|后再|后方|方可|通过后|尚缺|预计|可能|假设|建议|审批后|评审后|安排|为防|确保|保持|跟踪|继续|观察|关注',line):
            addendum = '未能从首检表核实该段，请人工确认'
            if n not in flags:
                items.append(dict(section=n,point='',source='仅有首检原表',field='执行状态',
                                  quote=line,claim=line,actual=addendum,verdict='人工核查'))
        if n in flags:
            for reason in dict.fromkeys(flags[n]):
                items.append(dict(section=n,point='',source='仅有首检原表',field='证据范围',
                                  quote=line,claim=line,actual=reason,verdict='矛盾或缺证'))
        elif not items and any(re.search(rx,line) for _,rx in TOPICS) and not (
                FUTURE.search(line) or re.search('未|禁止|尚无|无权|没有|不予|不准|不可|尚待|后再|通过后',line)):
            items.append(dict(section=n,point='',source='仅有首检原表',field='证据范围',
                              quote=line,claim=line,actual='核实执行状态和签认依据',verdict='人工核查'))
        for item in items:
            if item['verdict']=='矛盾或缺证' and item['field']!='证据范围':
                reason = f"{item['source']} · {item['field']} “{item['claim']}” · {item['actual']}"
                if reason not in flags.setdefault(n,[]) and len(flags[n])<20:
                    flags[n].append(reason)
        facts.extend(items)
    manual = sorted({f['section'] for f in facts if f['verdict']=='人工核查'})
    return dict(reasons=flags,local=sorted(flags),manual=manual,facts=facts,needsHuman=True,
                disposition='退回核证' if flags else '待人工解释' if manual else '未发现已知冲突，待主管复核')


def review(rows,draft):
    return analyze(rows,draft)['reasons']


def audit_group(group,call):
    out = legacy_group(group,call)
    for doc,res in zip(group,out):
        result = analyze(doc['docs'][1]['rows'],doc['draft'])
        res.update(result)
        if res['block'] is not None:
            res['block'] = sorted(set(res['block']) | set(result['local']))
            if res['block']:
                res['disposition'] = '存在异议，待核证'
        else:
            res['disposition'] = '远程核查未完成'
    return out
