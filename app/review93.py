"""8D evidence review for normalized, three-decimal millimetre readings."""
import re
import unicodedata
from decimal import Decimal
from claims92 import review as previous, audit_group as previous_group, prompt

POINT = re.compile(r'(?:第|测点|点位|行号|M|行)\s*0*(\d{1,3})(?:[点行号]|个?尺寸)?', re.I)
LIMIT = re.compile(r'([上下])限(?:为|是|:|=)?(\d+(?:\.\d+)?)(毫米|微米|厘米|[μu]m|mm|cm)', re.I)
STATUS = re.compile(
    r'(?P<not_out>未超差|无超差|未超限|无超限|未越限|无越限)'
    r'|(?P<not_high>不高于上限|未超过上限|不超过上限)'
    r'|(?P<not_low>不低于下限|未低于下限)'
    r'|(?P<low>低于下限|小于下限|不足下限|低于最小值|下越限|下超差)'
    r'|(?P<high>超过上限|超出上限|高于上限|大于上限|上越限|上超差)'
    r'|(?P<edge>触及[上下]限|(?:恰好|正好)?等于[上下]限|触[上下]限|触限|压线)'
    r'|(?P<inside>限内|公差内|处于合格区间|区间内|合格)'
    r'|(?P<outside>越限|超差|超限|不合格|公差外)')
STATES = dict(low='低于下限', high='高于上限', edge='触限', inside='限内')
SCALE = {'微米':Decimal('.001'),'μm':Decimal('.001'),'um':Decimal('.001'),
         'cm':Decimal(10),'厘米':Decimal(10)}
BATCH = re.compile(
    r'(?:客户|顾客|用户)(?:已|曾)?(?:反馈|投诉|退货|索赔|抱怨)'
    r'|(?:不良率|缺陷率|合格率|报废率|退货率|超差率).{0,9}\d+(?:\.\d+)?%'
    r'|(?:全检|抽检|筛查|筛选|复检|本批|同批|批次|整批|挑出|检出|退货|报废|判退|发现|共计?|共有).{0,18}\d+件'
    r'|(?:全检|抽检|复检)(?:确认|发现|证实|证明|表明|结果显示)'
    r'|\d+件(?:不良|超差|报废|判退|退货|返工)')
NONFACT = re.compile(r'待核|待查|尚未|未有|未见|未获|未确认|未发现|没有|暂无|无证据|无法|不能|不代表|不足以|不支持|并非|是否|能否|假设|可能|计划|建议|假如|如果|拟|若|预计|目标|待确认|待验证|需核实|请核对|尚无|未收到')
BOUNDARY = re.compile(r'[。;!\n]|但是|不过|然而|但|却|实际为|(?=且已)')
# Only replace complete prospective clauses before running the older keyword rules.
# An adjacent statement about an accomplished action must still be checked.
FUTURE_ONLY = re.compile(
    r'(?:(?:待|经)?(?:审批|批准|核准|评审|签字|审核)(?:通过)?后(?:再|方可|才可|将)?(?:关闭|结案|放行|归档|转序)(?:工单|本单|问题)?'
    r'|(?:验证|确认|检查|核实|评估)[^,;。!?\n]{0,20}?(?:是否|能否)(?:达到|满足|符合|恢复|通过)[^,;。!?\n]{0,15})[?]?')

def prospective(draft):
    def mask(m):
        s = m[0].strip()
        if FUTURE_ONLY.fullmatch(s) and not re.search('已|完成|证实|确定|批准了|实际|结论|导致|[0-9]',s):
            return '待核'
        return m[0]
    return [re.sub(r'[^,;。!\n]+',mask,unicodedata.normalize('NFKC',line)) for line in draft]

def status(row):
    low, high, x = map(Decimal,row[:3])
    return ('low' if x<low else 'high' if x>high else
            'edge' if x in (low,high) else 'inside')

def claims(rows,line):
    text = re.sub(r'\s+','',unicodedata.normalize('NFKC',line))
    states = [status(row) if row and len(row)>=3 and row[2] not in (None,'','?','-') else None for row in rows]
    numerals = '一 二 三 四 五 六 七 八 九 十 十一 十二'.split()
    text = re.sub(r'第(十二|十一|[一二三四五六七八九十])(?=[行点])',
                  lambda m: '第'+str(numerals.index(m[1])+1), text)
    mentioned = set()
    for sentence in BOUNDARY.split(text):
        current = None
        for part in sentence.split(','):
            if not part or part.endswith('?'):
                continue
            if re.search(r'(?:整批|全批|本批|同批)(?:均|全部|共计|共)?(?:未见不良|无不良|全数合格|合格|零缺陷|无超差|未发现不良|[0-9]+件均)',part) and not re.search(r'待核|若|假设|无法|是否|建议|需确认|不能|未确认',part):
                yield '单件首检不能证明整批质量，请补交批次检验记录'
            if NONFACT.search(part) and not re.search(r'已(?:经|有|完成|确认|发现|查明|证实)|实际已',part):
                current = None
                continue
            if BATCH.search(part):
                yield '首件测量不能证明客诉、全检或批次结果，请核对原始记录与样本分母'
            # A point reference remains in effect across a comma, never across a full stop.
            chunks = re.split(r'(?=(?:第|测点|点位|行号|M)\d+)',part)
            for chunk in chunks:
                if not chunk:
                    continue
                ref = POINT.search(chunk)
                if ref:
                    current = int(ref[1])-1
                    if not 0 <= current < len(rows):
                        yield '测点引用超出首检表'
                        current = None
                        continue
                    mentioned.add(current)
                all_rows = re.search(r'全部|全数|所有|每个|各(?:点|项|尺寸)|(?:均|都)(?:在|为|处于)?(?:限内|合格|超差|越限|公差内)|首件合格',chunk)
                subset = re.search(r'其余|其他|剩余',chunk)
                if ref and re.search(r'\d+、\d+',chunk):
                    listed = re.search(r'\d+(?:、\d+)+',chunk)
                    indices = [int(v)-1 for v in listed[0].split('、')]
                    if any(not 0<=i<len(rows) for i in indices):
                        yield '测点引用超出首检表'
                    indices = [i for i in indices if 0<=i<len(rows)]
                    mentioned.update(indices)
                elif subset:
                    indices = [i for i in range(len(rows)) if i not in mentioned]
                elif all_rows and not ref and '、' in chunk:
                    # Do not expand an unnumbered list of features to every row.
                    indices = []
                elif all_rows and not ref:
                    indices = list(range(len(rows)))
                elif current is not None:
                    indices = [current]
                else:
                    indices = [0] if len(rows)==1 else []
                for i in indices:
                    if states[i] is None:
                        if STATUS.search(chunk):
                            yield f'第{i+1}点缺少完整测量数据，请补测'
                        continue
                    low,high,x = rows[i][:3]
                    for m in LIMIT.finditer(chunk):
                        bound = low if m[1]=='下' else high
                        if Decimal(m[2])*SCALE.get(m[3].lower(),1)!=Decimal(bound):
                            yield f'第{i+1}点{m[1]}限应为 {bound} mm，请核对图纸'
                    for m in STATUS.finditer(chunk):
                        if re.search(r'(?:未|没|不是|不应|不|无|是否|并非|防止|避免|如有)$',chunk[:m.start()]):
                            continue
                        kind = m.lastgroup
                        ok = states[i]==kind or (kind=='outside' and states[i] in ('low','high'))
                        if kind=='not_out':
                            ok = states[i] in ('inside','edge')
                        if kind in ('not_high','not_low'):
                            ok = states[i]!=kind[4:]
                        if kind=='edge' and ('上限' in m[0] or '下限' in m[0]):
                            ok = ok and Decimal(x)==Decimal(high if '上限' in m[0] else low)
                        if not ok:
                            yield f'第{i+1}点实测 {x} mm，范围 {low} 至 {high} mm，应为{STATES[states[i]]}，与“{m[0]}”不符'

def review(rows,draft):
    flags = previous(rows,prospective(draft))
    for reason in dict.fromkeys(claims(rows,draft[1])):
        flags.setdefault(2,[]).append(reason)
        if len(flags[2])>=12:
            break
    return flags

def audit_group(group,call):
    # Keep remote objections and failed responses. Send unmodified text to the reviewer.
    shadow = [dict(doc,draft=prospective(doc['draft'])) for doc in group]
    originals = {doc['id']:doc for doc in group}
    # Older reviewers can set D2 aside when the quoted number alone is correct.
    # Keep any explicit D2 objection returned by the remote reviewer.
    objections = set()
    def request(batch):
        answers = call([originals[d['id']] for d in batch])
        if isinstance(answers,dict):
            for key,response in answers.items():
                if isinstance(response,dict) and isinstance(response.get('block'),list) and 2 in response['block']:
                    objections.add(key)
        return answers
    result = previous_group(shadow,request)
    for doc,r in zip(group,result):
        why = review(doc['docs'][1]['rows'],doc['draft'])
        if doc['id'] in objections and r['block'] is not None:
            r['block']=sorted(set(r['block'])|{2})
        r.update(reasons=why,local=sorted(why),needsHuman=True)
        if r['block'] is not None:
            r['block']=sorted(set(r['block'])|set(why))
    return result
