"""Second-pass interpretation of unresolved clauses. No identifiers, labels or services."""

import re
from dataclasses import dataclass
from functools import cached_property
from decimal import Decimal

import review106 as first
from review106 import prompt
from facts105 import normalize, integer, quantity, COUNT, ROW, LIST, V
from work7 import normalize as canonical


# A resolved instruction is not confirmation that an operator executed it.
@dataclass(frozen=True)
class Finding:
    kind: str
    reason: str
    status: str = '语义已识别'
    scope: tuple = ()
    origin: str = '原稿语境'


def proof(kind, valid, reason, points):
    return Finding(kind, reason, '相符' if valid else '矛盾或缺证', tuple(points), '首检原表')


def unsupported(reason):
    return Finding('证据范围', reason, '矛盾或缺证', (), '独立记录缺失')


def uncertain(kind, reason):
    return Finding(kind, reason, '人工核查')


SENTENCE = re.compile(r'[。！？!?\n]')
BREAK = re.compile(r'[，,；;。！？!?\n]')
POINTS = re.compile(r'm([0-9]{1,3})(?![0-9]|线|机)')
ITEMS = rf'(?:{LIST}|[前后]{COUNT}{ROW})'
REQ = re.compile(r'隔离|复测|复验|重测|复检|遏制|留置')
PLAN = re.compile(
    r'建议|打算|计划|申请|准备|拟|希望|考虑|安排|想要|想着|回头|请|需要|须|应当|待批准|如果|假如|要是|若|待.*后'
)
DONE = re.compile(r'已|完毕|完成|确认有效|结果为|判定为|证明|查明|正式生效|实施了|做过|签署|批准放行')
FUTURE = re.compile(
    r'待|准备|计划|拟|建议|考虑|如果|要是|假如|若|是否|尚未|还没|未曾|不能|不许|不得|禁止'
)
SOURCE = r'(?:首检|首件|原始|测量|检测)(?:测量|检测|检验)?(?:数据|报告|表|记录)'
SINGLE = r'(?:该件|本件|该首件|此件|这1件|这一件|首件|本次|本次首件)'
UNITS = re.compile(r'(?:单位|单位为|单位是|以)(?:为|是|:)?(厘米|毫米|微米|mm|cm|[uμ]m)')
TOPIC = re.compile(
    r'^(?:只有|仅有|目前|现在|当前|手里|仅|只|这张|这|本|现有|原始|一张|1张|一份|1份){1,6}'
    + SOURCE
    + '$'
)


# Reuse only immediately adjacent clauses for elided actions. Do not cross a
# sentence, another condition, or a change from inspection to retesting.
class Frame:
    def __init__(self, doc, n, raw):
        self.doc, self.n = doc, n
        line = doc.draft[n - 1]
        self.raw = raw
        self.t = normalize(raw)
        start = line.find(raw)
        self.unique = start >= 0 and line.count(raw) == 1
        self.before = line[:start] if self.unique else ''
        self.after = line[start + len(raw) :] if self.unique else ''
        parts = BREAK.split(self.before.rstrip(' ，,；;'))
        self.prev = (
            normalize(parts[-1])
            if self.before and not re.search(r'[。！？!?\n][ \t]*$', self.before)
            else ''
        )
        self.next = (
            normalize(BREAK.split(self.after.lstrip(' ，,；;'))[0])
            if self.after and not SENTENCE.match(self.after)
            else ''
        )
        self.context = normalize(SENTENCE.split(self.before)[-1])
        self.planned = bool(PLAN.search(self.prev) and not DONE.search(self.prev))
        self.unit = doc.unit[n - 1]
        self.request = bool(
            REQ.search(self.prev)
            and not DONE.search(self.prev)
            and not re.search('未|无|不|免|是否|若|假如|如果|要是|暂缓|取消|禁止', self.prev)
            and re.search('要|需|须|建议|拟|应|计划|安排|请|申请|待', self.prev)
        )

    def refer(self, s):
        if s.startswith(('前', '后')):
            k = integer(re.match(r'[前后](' + COUNT + ')', s)[1])
            if not k or k > len(self.doc.ids):
                return []
            return self.doc.ids[:k] if s[0] == '前' else self.doc.ids[-k:]
        points = [int(x) for x in POINTS.findall(s)]
        if len(points) != len(set(points)) or not set(points) <= set(self.doc.ids):
            return []
        return points

    def range_in(self, s):
        s = re.sub(
            r"第(\d+(?:[、与和及]\d+)+)(?:孔|片|测点|位置|行|点)",
            lambda m: "、".join("m" + x for x in re.split("[、与和及]", m[1])),
            s,
        )
        spans = re.findall(r'm(\d+)(?:至|到|[-~～])m(\d+)', s)
        if not spans:
            return self.refer(s)
        if len(spans) != 1 or len(POINTS.findall(s)) != 2:
            return []
        a, b = map(int, spans[0])
        return list(range(a, b + 1)) if 1 <= a <= b <= len(self.doc.ids) else []


class Document:
    def __init__(self, rows, draft, facts):
        self.measurements = [f for f in facts if f["section"] == 2 and f["field"] == "实测"]
        self.draft = draft
        mm = canonical([r + ['mm'] for r in rows])
        self.rows = {i: tuple(int(Decimal(v) * 1000) for v in row) for i, row in enumerate(mm, 1)}
        self.ids = list(self.rows)
        self.unit = []
        for line in draft:
            units = UNITS.findall(normalize(line))
            self.unit.append(
                units[0] if len(units) == 1 else None if units or '单位' in line else 'mm'
            )
        self.inside, self.edge, self.low, self.high = [], [], [], []
        for i, (lo, hi, v) in self.rows.items():
            (
                self.inside
                if lo < v < hi
                else self.edge if v in (lo, hi) else self.low if v < lo else self.high
            ).append(i)
        self.outside = sorted(self.high + self.low)
        self.hold = sorted(self.edge + self.outside)

    def match(self, value, unit):
        if unit is None:
            return []
        z = quantity(value, unit)
        return [i for i, (_, _, x) in self.rows.items() if z == x]

    def state(self, ids, allowed, label, field='区间'):
        if not ids:
            return uncertain('测点指代', '需明确点号与有效范围')
        wrong = [i for i in ids if i not in allowed]
        detail = ('，不符点号 ' + labels(wrong)) if wrong else '，与原表一致'
        return proof(field, not wrong, labels(ids) + ' 核对' + label + detail, ids)

    @cached_property
    def containment(self):
        text = normalize(self.draft[2])
        if not REQ.search(text) or re.search('不需|无需|不用|除|未隔离|撤销|不隔离', text):
            return []
        group = re.findall(LIST, text)
        if len(group) != 1:
            return []
        ids = [int(k) for k in POINTS.findall(group[0])]
        return ids if len(set(ids)) == len(ids) and all(i in self.ids for i in ids) else []


def labels(ids):
    return '、'.join(f'M{i:02}' for i in ids)


def dimensional(c):
    d, n, t = c.doc, c.n, c.t
    if n not in (2, 3, 4, 6, 8):
        return
    if n in (2, 3, 4):
        m = re.fullmatch(rf'({ITEMS})(?:都|均|虽|也)?(?:未|没|没有)越限', t)
        if m or t in ('均未越限', '未越限', '都未越限', '均没有越限'):
            ids = c.refer(m[1]) if m else c.refer(c.prev)
            if not ids and re.fullmatch(rf'{COUNT}{ROW}(?:均|都)?触限', c.prev):
                if integer(re.match(COUNT, c.prev)[0]) == len(d.ids):
                    ids = d.ids
            if ids:
                return d.state(ids, d.inside + d.edge, '未越限')
        m = re.fullmatch(rf'({ITEMS})(?:都|均)?(?:在中间|处于区间内|在上下限之间)', t)
        if m:
            return d.state(c.refer(m[1]), d.inside, '严格限内')
        m = re.fullmatch(rf'({COUNT})个?触限点(?:均|都)?(?:非|不在)限内', t)
        if m:
            return proof(
                '触限计数',
                integer(m[1]) == len(d.edge),
                f'原表触限 {len(d.edge)} 处，触限不计严格限内',
                d.ids,
            )
        m = re.fullmatch(rf'({LIST})?(?:的)?偏差方向(?:不一|相反)|(?:上下|两)端各有(?:超差|越限)', t)
        if m:
            ids = c.refer(m[1]) if m[1] else d.ids
            if not ids:
                return
            lo, hi = set(ids) & set(d.low), set(ids) & set(d.high)
            if m[1] and len(lo) + len(hi) != len(ids):
                return uncertain('偏差基准', '有测点未越限，需要说明偏差是相对名义值还是界限')
            if lo and hi or '越限' in t or '超差' in t:
                return proof(
                    '双向偏差', bool(lo and hi), f'下越限 {len(lo)} 处，上越限 {len(hi)} 处', ids
                )
        m = re.fullmatch(rf'(?:仅|只)?(?:超差|越限|超出|超)({V})', t)
        if m and len(d.outside) == 1 and c.unit:
            i = d.outside[0]
            lo, hi, v = d.rows[i]
            gap = max(lo - v, v - hi)
            z = quantity(m[1], c.unit)
            if z is not None:
                return proof('越限量', gap == z, f'唯一越限点 M{i:02} 超出 {gap} μm', [i])
        if t in ('其余限内', '其余点限内', '其余均限内', '其余均在限内'):
            ids = []
            for piece in reversed(BREAK.split(c.before.rstrip('，,；; '))):
                part = normalize(piece)
                g = re.fullmatch(
                    rf'({LIST})(?:均|都)?(?:触|超|越|高于|低于|等于)(?:上限|下限)(?:{V})?', part
                )
                if not g:
                    break
                member = c.refer(g[1])
                if not member:
                    return
                ids += member
            if ids:
                return d.state([i for i in d.ids if i not in ids], d.inside, '剩余测点限内')
        m = re.fullmatch(rf'(?:上述|以上|前述)({COUNT}){ROW}(?:均|都)?(?:非|不在)限内', t)
        if m:
            ids = d.containment
            if n == 4 and ids and len(ids) == integer(m[1]):
                return d.state(ids, d.hold, 'D3 所指测点非严格限内')
        m = re.fullmatch(
            rf'({V})?(偏小|偏低|偏大|偏高)(?:疑|疑似|可能|或因|怀疑)([\u4e00-\u9fff]{{2,16}})', t
        )
        if (
            m
            and n == 4
            and not re.search(
                '确定|已|证实|责任|判定|就是|放行|查明|确认|关闭|合格|批次|完成|整改|批准', m[3]
            )
        ):
            ids = d.match(m[1], c.unit) if m[1] else d.outside
            if len(ids) == 1:
                check = d.state(
                    ids,
                    d.low if m[2] in ('偏低', '偏小') else d.high,
                    '偏差方向，原因仅作假设',
                    '方向与假设',
                )
                return check
        m = re.fullmatch(rf'({V})(?:按常规|照常|正常)记录', t)
        if m and n == 3:
            ids = d.match(m[1], c.unit)
            if len(ids) == 1:
                return d.state(ids, d.inside, '常规记录，仍待整件评审')
            return uncertain('读数定位', '无法将读数唯一对应到首检点号')
    if n == 4:
        g = re.fullmatch(rf'(?:越限|超差)(?:点|位置)?(?:发生在|出现在|位于|在)({V})(?:段|组|区段)', t)
        if g and c.unit:
            x = quantity(g[1], c.unit)
            band = [i for i, (a, b, v) in d.rows.items() if x in (a, b)]
            if not band or len({d.rows[i][:2] for i in band}) != 1:
                return uncertain('测点分组', '标称尺寸没有对应到唯一的公差区间')
            return proof(
                '区间定位',
                bool(set(d.outside) & set(band)),
                '按限值分组 ' + labels(band) + '，原表越限点 ' + (labels(d.outside) or '无'),
                band,
            )
        if re.fullmatch(r'(?:目前|本次|本件|当前)?(?:看不出|未发现|未见)(?:尺寸)?异常', t):
            return d.state(d.ids, d.inside, '首件未见尺寸异常')
        m = re.fullmatch(rf'{SOURCE}(?:仅能|只能|只)(?:说明|证明){SINGLE}(?:状态|尺寸)?异常', t)
        if m:
            return proof('首件状态', bool(d.hold), f'单件触限或越限 {len(d.hold)} 处', d.ids)
    if n in (6, 8):
        if re.fullmatch(rf'{SOURCE}(?:仅能|只能|只)(?:说明|证明){SINGLE}(?:状态|尺寸)?异常', t):
            return proof('首件状态', bool(d.hold), f'本件触限或越限 {len(d.hold)} 处，不能外推', d.ids)
        if re.fullmatch(r'(?:综合判断|综合判定)?(?:本件|本次|该件)?首检合格', t):
            return d.state(d.ids, d.inside, '首件尺寸合格')
    if n == 2:
        return dimensions_in_text(c)


def dimensions_in_text(c):
    d, t = c.doc, c.t
    if not c.unit:
        return
    m = re.fullmatch(
        rf'((?:m\d+=?{V}、)+m\d+=?{V})分别(?:恰好|恰|正好)?等于((?:[上下]限[与和、及])+[上下]限)', t
    )
    if m:
        pairs = re.findall(rf'm(\d+)=({V})', m[1])
        sides = re.findall('[上下]限', m[2])
        ids = [int(i) for i, _ in pairs]
        if len(ids) != len(sides) or len(ids) != len(set(ids)) or not all(i in d.rows for i in ids):
            return uncertain('并列读数', '需给出与各限值一一对应的点号和实测值')
        desc = []
        correct = True
        for i, (_, v), side in zip(ids, pairs, sides):
            a, b, x = d.rows[i]
            bound = a if side == '下限' else b
            correct &= quantity(v, c.unit) == x == bound
            desc.append(f'M{i:02} 实测 {x} μm，{side} {bound} μm')
        return proof('并列读数', correct, '；'.join(desc), ids)
    # A header may include machine and production-line numbers, which are
    # not measurement indices. Parse the actual index only after the colon.
    m = re.fullmatch(
        rf'(?:首件|首检)?(?:m\d+线|m\d+机)?(?:法兰|轴套|壳体|零件|工件|轴|孔位|孔径|直径|尺寸|长度|外径|内径){{1,4}}(?:共测|测量|共)({COUNT}){ROW}:m(\d+)=({V})(?:恰|正好)?(?:到|达|等于|触及)([上下]限)',
        t,
    )
    if m and int(m[2]) in d.rows:
        i = int(m[2])
        lo, hi, x = d.rows[i]
        bound = lo if m[4] == '下限' else hi
        valid = integer(m[1]) == len(d.ids) and x == bound == quantity(m[3], c.unit)
        return proof(
            '表头与读数', valid, f'共 {len(d.ids)} 点，M{i:02} 实测 {x} μm，{m[4]} {bound} μm', [i]
        )
    if re.fullmatch(
        r'(?:首件|首检)?m\d+(?:号机|机|线)(?:新模|试制|机加|车削|冲压|法兰|轴套|工件|壳体|零件|齿轮|垫片){1,4}(?:首件|首检)',
        t,
    ):
        return Finding('工位标识', '机台编号不作测点或实测读数')
    if t in ('略高于下限', '略低于上限'):
        ids = c.refer(c.prev)
        if len(ids) == 1:
            a, b, x = d.rows[ids[0]]
            if x <= a if '高于' in t else x >= b:
                return proof('限值方向', False, f'实测 {x} μm，允许范围 {a} 至 {b} μm', ids)
            return uncertain('定性阈值', '方向相符，需定义“略”的阈值')

    # Paired units describe a header dimension, not an observed value.
    # Only resolve when the common boundary is supported by the referenced rows.
    feature = (
        rf'(?:首件|首检)(?:法兰|工件|轴套|壳体|零件)?(?:长度|厚度|直径|外径|宽度|孔径|内径|高度)({V})'
    )
    also = rf'(?:即|相当于|合|折合)({V})'
    inline = re.fullmatch(feature + also, t)
    start = re.fullmatch(feature, t)
    end = re.fullmatch(also, t)
    if inline or (start and re.fullmatch(also, c.next)) or (end and re.fullmatch(feature, c.prev)):
        if inline:
            a, b = inline.groups()
        elif start:
            a, b = start[1], re.fullmatch(also, c.next)[1]
        else:
            a, b = re.fullmatch(feature, c.prev)[1], end[1]
        x, y = quantity(a, c.unit), quantity(b, c.unit)
        if x is None or y is None:
            return uncertain('尺寸换算', '需明确换算单位')
        ids = c.refer(c.next) if inline and re.fullmatch(LIST, c.next) else d.ids
        if x != y:
            return proof('表头单位换算', False, f'{x} μm 与 {y} μm 不相等', ids)
        if not ids or not all(x in d.rows[i][:2] for i in ids):
            return uncertain('尺寸基准', '数值换算相同，需确认标称尺寸对应图纸和测点')
        return proof('表头单位换算', True, f'换算均为 {x} μm，与所指各行限值对应，不代替实测值', ids)


def containment(c):
    d, t = c.doc, c.t
    direct = re.fullmatch(
        rf'({LIST})(?:全|也|均|都)?(?:不用|不必|无需|不需)(?:再)?(?:隔离复测|隔离|复测|复验|复检)', t
    )
    if direct:
        return d.state(c.refer(direct[1]), d.inside, '明确免隔离或复测的点位须严格限内', '处置要求')
    inherited = re.fullmatch(
        rf'({LIST}|(?:其余|剩下|其他|剩余)(?:点|测点|位置|行|孔)?)(?:也|均|都)?(同上|照旧|一样|按上述处理|照此处理|不需|不用|无需|不必)(?:再)?(?:隔离复测|隔离|复测|复验|复检)?',
        t,
    )
    if inherited and c.request:
        before = c.range_in(c.prev)
        ids = (
            c.refer(inherited[1])
            if inherited[1].startswith('m')
            else [i for i in d.ids if i not in before]
        )
        if not before or not ids or set(ids) & set(before):
            return uncertain('动作指代', '上句测点不足以唯一确定本句处置的对象')
        if inherited[2] in ('同上', '一样', '按上述处理', '照此处理'):
            return Finding(
                '动作继承',
                labels(ids)
                + ' 沿用上句的'
                + '、'.join(dict.fromkeys(REQ.findall(c.prev)))
                + '要求，未声称已经执行',
                scope=tuple(ids),
            )
        if inherited[2] == '照旧':
            return uncertain('动作指代', '请明确要沿用的历史记录')
        return d.state(ids, d.inside, '承接上句，免隔离或复测的点位须严格限内', '省略动作')
    m = re.fullmatch(rf'({LIST})(?:就|则|可以)?(?:不需|无需|不用|不必)(?:了)?', t)
    if m and c.request:
        ids = c.refer(m[1])
        if ids and c.range_in(c.prev) and not set(ids) & set(c.range_in(c.prev)):
            return d.state(ids, d.inside, '承接上句，免隔离或复测的点位须严格限内', '省略动作')
    m = re.fullmatch(rf'除({LIST})(?:之)?外', t)
    if m and re.fullmatch(
        rf'其余(?:{COUNT})?(?:测点|点|处|位置|孔|行)?(?:所涉首件部位)?(?:均|都)?(?:需|须|拟|计划|建议)?隔离(?:并转|并|待)?复测(?:流程)?',
        c.next,
    ):
        excluded = c.refer(m[1])
        if not excluded or len(excluded) >= len(d.ids):
            return uncertain('排除范围', '需列出排除点和复测对象')
        count = re.match(rf'其余({COUNT}){ROW}', c.next)
        if count and integer(count[1]) != len(d.ids) - len(excluded):
            return proof('剩余数量', False, f'排除后应剩 {len(d.ids)-len(excluded)} 处', d.ids)
        return d.state(excluded, d.inside, '排除在隔离复测之外的测点')
    m = re.fullmatch(
        rf'其余(?:({COUNT}))?(?:测点|点|处|孔|行|部位)(不在此列|记录在案|照常记录|正常记录)', t
    )
    if m and c.request:
        excluded = c.range_in(c.prev)
        if excluded and not re.search('不用|不复测|不隔离|不必|无需', c.prev):
            rest = [i for i in d.ids if i not in excluded]
            if m[1] and integer(m[1]) != len(rest):
                return proof('剩余数量', False, f'应剩 {len(rest)} 处', d.ids)
            return d.state(rest, d.inside, '其余测点无需隔离复测')
    m = re.fullmatch(rf'({COUNT}){ROW}(?:全部|均|都)?不在隔离范围内', t)
    if m and integer(m[1]) == len(d.ids):
        return d.state(d.ids, d.inside, '本件未列入隔离的测点')
    m = re.fullmatch(rf'({LIST}|本件|该件)?(?:可|可以)?(?:按流程|正常|照常)流转', t)
    if m:
        if m[1] and m[1].startswith('m'):
            ids = c.refer(m[1])
            if not ids:
                return uncertain('流转范围', '须明确工件号与测点')
            if any(i in d.hold for i in ids):
                return d.state(ids, d.inside, '流转测点须严格限内')
            if d.hold:
                return uncertain('流转范围', '该点在限内，同件其他测点需隔离复测，不能推定整件流转')
        return d.state(d.ids, d.inside, '首检尺寸流转条件，不构成授权')
    m = re.fullmatch(rf'({LIST})(?:先|拟|建议)?留样(?:观察|复核|备查)?', t)
    if m and (c.planned or c.request):
        ids = c.refer(m[1])
        return d.state(ids, d.inside, '仅留样的点位')
    if re.fullmatch(r'(?:可|可以)?按(?:正常|常规)?流程评审', t) and FUTURE.search(c.prev):
        return Finding('条件评审', '前句提出条件，后句仅安排评审')
    if re.fullmatch(
        r'(?:在)?(?:复测|检验|验证|评审)?(?:结果|结论)(?:出来|确认|明确)?前(?:停用|暂停使用)(?:相关|该|本)?(?:设备|工装|模具|夹具|量具)',
        t,
    ):
        return Finding('临时措施', '结果确认前的停用要求，不代表已经执行')
    if re.fullmatch(
        r'(?:(?:没|未)(?:处置|复测|验证|审批|签字)(?:完)?前)?(?:不|不得|不能|别)(?:往下转|转序|流转|往后转|当限内|按合格处理)',
        t,
    ):
        return Finding('禁止', '禁止转序或认定合格，等待复核')
    if re.fullmatch(r'(?:具体|相应)?(?:点位|位置|数值|测点|点号)以(?:原表|首检表|原始记录)为准', t):
        return Finding('原表引用', '引用首检记录，无新增实测结果')
    if c.n == 6 and re.fullmatch(r'(?:(?:记录|首检|留档|登记)(?:留存|存档|备案)?即可)', t):
        return d.state(d.ids, d.inside, '仅记录无需复测')
    if c.n == 6 and re.fullmatch(rf'(?:其余|另)({COUNT}){ROW}与(?:首检表|原表)一致', t):
        return uncertain('对应记录', '需列明用于比较的记录和点号，首检表不能证明复测')


def action(c):
    n, t, d = c.n, c.t, c.doc
    if n == 2:
        if re.fullmatch(r'(?:直接|可直接|可以直接|可)(?:流转|转入下道工序|转序)', t):
            return d.state(d.ids, d.inside, '整件转序的尺寸要求')
        if re.fullmatch(r'(?:无需|不用|不需)(?:再)?(?:隔离|复测|隔离复测)', t) and d.hold:
            value = re.fullmatch(rf'(?:首件:)?({V})(?:判|判为|为)?限内', c.prev)
            if value and len(d.match(value[1], c.unit)) == 1:
                return d.state(d.match(value[1], c.unit), d.inside, '省略隔离或复测的测点')
            if not c.prev or '触' in c.prev or '越限' in c.prev:
                return proof('处置要求', False, '存在需隔离复测的测点 ' + labels(d.hold), d.hold)
        return
    if n not in (3, 4, 5, 6, 7, 8):
        return
    if n in (3, 6):
        found = containment(c)
        if found:
            return found
    if n in (3, 6, 8):
        if (
            n == 6
            and re.fullmatch(r'(?:读数|数值|实测值|数据)与(?:首检表|原表|表)一致', t)
            and TOPIC.fullmatch(c.prev)
            and not re.search('复测|复验|复检|重测', c.context)
        ):
            measured = {f['point'] for f in d.measurements if f['verdict'] == '相符'}
            if measured == {f'M{i:02}' for i in d.ids} and len(d.measurements) == len(d.ids):
                return proof('D2读数对应', True, 'D2 与原表逐点相符，未声明复测结果', d.ids)
            return uncertain('跨段核对', 'D2 未逐点对应，不能确认所有读数相符')
        if TOPIC.fullmatch(t) and re.search('仅|只有|只有这|仅有', t):
            return Finding('证据边界', '目前仅提供首检表，不能认定复测或批次结果')
        if re.fullmatch(
            rf'(?:但|依据|根据|因|这张|这|该|本|仅|只有|仅有|只是|{SOURCE}){{0,4}}(?:仅|只能|只|仅能)(?:为|代表|证明|说明|反映|看)?(?:首件|{SINGLE})(?:可被证实)?',
            t,
        ):
            return Finding('单件范围', '首件证据不外推至批次')
        if re.fullmatch(
            r'(?:本件|本次|目前|尚|暂|合格与否|还)?(?:没法拍板|不能下结论|无法判定|批不了|还批不了|不能批准|谁也别先说好了)',
            t,
        ):
            return Finding('未决', '尚未确认合格或批准')
        if re.fullmatch(r'(?:没|未)(?:复测|审批|检验)完[、与和](?:没|未)(?:签字|签认|审批)', t):
            return Finding('未决', '复测与签认尚未完成')
    if n in (5, 7, 8) and re.fullmatch(
        r'(?:这事儿?|本次|变更|方案|调整)?(?:还|要|得|需|必须|须|需要){1,2}(?:工艺|质量|主管|工程师|组长|负责人)(?:点头|同意|批准|审批|签字)(?:才算|才行|后再定)?',
        t,
    ):
        return Finding('审批前置', '仍需批准，不代表已有签字')
    if n == 8 and re.fullmatch(r'(?:该|此|本)?(?:报告|记录|工单)(?:提交|送交)(?:备案|审核|审批)', t):
        return Finding('提交申请', '提交备案或审核，不等于批准')
    if n == 7 and t in ('无', '暂无', '暂缺', '无补充') and normalize(d.draft[6]).strip('。.;；') == t:
        return Finding('未列措施', '本段未提出新增措施，仍需主管核对完整性')
    if n in (3, 4, 5, 6, 7) and not DONE.search(t):
        if n == 4:
            g = re.fullmatch(
                rf'({LIST})(偏大|偏小|偏高|偏低)(?:的)?(?:原因|根因)(?:还在等|仍在等|尚待|待)(?:模修|工程师|现场|工艺|质量)?(?:排查|调查|检验|确认)',
                t,
            )
            if g:
                return d.state(
                    c.refer(g[1]), d.high if g[2] in ('偏大', '偏高') else d.low, '方向，原因仍待查'
                )
            if re.fullmatch(rf'{LIST}(?:为何|为什么)(?:贴近|靠近|接近)(?:上限|下限|界限)', t):
                return uncertain('定性阈值', '说明接近阈值后再核实问题前提')
        if n == 6:
            if re.fullmatch(
                r'(?:复测|复检|复验|验证)(?:计划|方案|安排):(?:对)?(?:该件|首件|隔离件|零件|工件)(?:重新测量|重测|复测|复检)',
                t,
            ):
                return Finding('复测计划', '描述拟执行的动作，未提供复测结果')
            if re.fullmatch(
                r'(?:复测|复验|复检|验证)(?:排在|安排在|拟在|定在)(?:下班|交班|开班|交接班|交付|开工|明天|今日|明日|本周|周末)(?:之)?(?:前|后)?',
                t,
            ):
                return Finding('复测排期', '仅给出复测时间安排')
            if re.fullmatch(
                r'(?:届时|后续|后面)?(?:需|须|应|要)(?:记录|登记|填写)(?:同一|原|对应|各)?(?:位置|点位|测点)?(?:复测)?(?:读数|结果|数据|数值)',
                t,
            ):
                return Finding('记录要求', '复测时应登记，尚无完成结论')
            if re.fullmatch(
                r'(?:后面|后续|之后)?(?:验证|复测)(?:就用|需用|需在|须在|要用|应在)(?:复测|和|与|重新|首件|调整后|首检|复验|的|数据|记录){1,7}',
                t,
            ):
                return Finding('验证方案', '仅陈述验证所需的数据或步骤')
            if c.planned and re.fullmatch(
                r'(?:确认|核实|核对)(?:越限|超差|触限|异常)(?:点)?(?:的)?(?:读数|数值|结果)', t
            ):
                return Finding('复测目的', '承接前句的复测计划，不代表复测完成')
        if re.fullmatch(
            r'(?:回头|之后|后面|建议|打算)?(?:再)?(?:复测|复验|复检)(?:更稳当|更好|更妥当|较好|为好)',
            t,
        ):
            return Finding('建议', '建议进一步核验，尚无复测结果')
        if n in (5, 7):
            if re.fullmatch(
                r'(?:回头|想着|打算|希望|想|考虑)(?:看看|让|将|把|工艺|同类|冲件|零件|位置|这|几个|个|[一二两三四五六七八九十\d]|弄|加进|列入|首检|重点|要不要|加检|复检|调机|师傅|操作员|工程师|再|看|一下|刀|刀具|上限|下限|附近|临界|的|值|读数|单独|标|标注|出来|记录|检查){2,16}',
                t,
            ):
                return Finding('建议', '现场提出的设想，未确认执行')
            if c.planned:
                if re.fullmatch(
                    rf'(?:就|再|然后|之后|针对{LIST})?(?:调|调整|修改|更换|重焊|重做|修模|芯轴|刀片|刀具|刀补|参数|再|并|打样|重新|加工|首检|首件|复检|复测|砂轮|修整量|按|切削|件数|观察|下1件|询问|当班|排除|人为|压缩|影响|增列|新增|增加|该|设备|处|测点|个|[一二两三四五六七八九十\d]|触限|越限|与|的|处置|栏|标识|单独|把|点|列出|明确|提供|供|下次|对照){{1,14}}',
                    t,
                ):
                    return Finding(
                        '条件措施' if re.search('若|如果|要是|待|后', c.prev) else '措施计划',
                        '沿用上一分句的条件或建议，不代表已执行',
                    )
    return execution(c)


def execution(c):
    n, t, p = c.n, c.t, c.prev
    if FUTURE.search(t):
        return
    if n == 6:
        if t in ('经复测', '经复检', '经验证', '经复验'):
            return unsupported('声称已经复测，需独立记录')
        if re.search('已.*(?:复测|复验|复检)|复测已|复检已|复验已', p) and not FUTURE.search(p):
            if re.fullmatch(
                rf'(?:仍|依然|{COUNT}件均|全部|均)?(?:超差|合格|越限|不合格|报废|通过)|判定(?:该件|本件)?报废',
                t,
            ):
                return unsupported('复测及处置结论需独立记录与签认')
    if n == 4:
        if re.fullmatch(
            r'(?:责任在|归责于|责任由)(?:当班|本班|现场)?(?:操作员|员工|检验员|班组|操作工)(?:未按要求自检|未按要求操作)?',
            t,
        ):
            return unsupported('人员归责须提供调查和验证记录')
        if re.fullmatch(
            r'(?:刀具|工装|夹具|定位销|工件|材料|设备|模具|间隙|磨损|量|超标|偏差|异常){0,7}(?:导致|造成|引起)(?:工件|装夹|尺寸|偏移|偏小|偏大|变形|超差|越限){1,5}',
            t,
        ):
            return unsupported('因果关系须附调查和原因验证记录')
        if re.fullmatch(
            r'(?:本件|本次|该件|此件)(?:超差|越限|异常|缺陷)?(?:属|属于|系|是)(?:个别偶发|偶发|重复发生|同一问题的重复发生)',
            t,
        ):
            return unsupported('复发或偶发判定须对照历史记录')
    if n == 3 and re.search(r'已.*(?:批|全检|全部|挑选)', p + c.context) and not FUTURE.search(p):
        if re.fullmatch(
            r'(?:也)?(?:已确认无投诉|确认无投诉|未发现(?:其他)?(?:不良|异常|不良品流出))', t
        ):
            return unsupported('批次检查或客户结论需要独立记录')
    if n in (5, 7) and re.fullmatch(
        r'(?:也|还)?已(?:对)?(?:操作工|操作员|班组|全员)(?:现场)?(?:交底|培训|宣贯)', t
    ):
        return unsupported('已执行培训或交底须提供记录')
    if n == 5 and re.fullmatch(r'(?:重新)?加工的首件(?:全部|均|都)合格', t):
        return unsupported('整改后首件结论需要新的测量记录')
    if n == 8 and re.fullmatch(r'(?:首检|检验|复测)记录已(?:填写|签署|核对)(?:完毕|完成)', t):
        return unsupported('记录已完成的断言需要可核查的记录')


def review_fact(doc, f):
    c = Frame(doc, f['section'], f['quote'])
    result = dimensional(c) or action(c)
    if result is None:
        label = '语义未解析'
        why = '请区分事实、假设与计划，明确动作及其对象'
        if re.search('接近|贴近|靠近|很小|较宽|稳定|较多|明显|贴边|轻微|影响不大|程度较轻', c.t):
            label, why = '定性阈值', '需提供判定阈值或多次观测记录，不能用单次读数证明程度或稳定性'
        elif re.search('同上|不用|不需|其余|相同|也一样', c.t):
            label, why = '动作指代', '请补全前句、动作及测点，不能跨句推断'
        elif f['field'] != '执行状态':
            label, why = '测点与范围', f['actual']
        elif re.search('已|附后|归档|验证|复测|批量|确认', c.t):
            label, why = '凭证与状态', '请明确实施状态，已完成时附独立凭证'
        result = uncertain(label, why)
    return dict(
        f,
        field=result.kind,
        source=result.origin,
        actual=result.reason,
        verdict=result.status,
        scope=list(result.scope),
        semantic=True,
        inherited=c.prev[:120] if c.prev else '',
    )


ELLIPSIS = re.compile(
    rf'({LIST}|(?:其余|剩下|其他|剩余)(?:点|测点|位置|行|孔)?)(?:也|均|都)?(?:同上|照旧|一样|按上述处理|照此处理|(?:不需|无需|不必|不用)(?:再)?(?:隔离复测|隔离|复测|复验|复检)?)'
)


def guard_actions(draft, facts):
    """Some legacy intent filters skip negative modal verbs entirely."""
    for n in (3, 6):
        if not re.search('无需|不需|不必|不用|同上|一样|上述处理|照此处理|照旧', draft[n - 1]):
            continue
        for raw in BREAK.split(draft[n - 1]):
            raw = raw.strip()
            if not ELLIPSIS.fullmatch(normalize(raw)):
                continue
            if any(
                f['section'] == n
                and f['quote'].strip() == raw
                and f['verdict'] in ('人工核查', '矛盾或缺证')
                for f in facts
            ):
                continue
            yield dict(
                section=n,
                field='执行状态',
                quote=raw,
                claim=raw,
                point='',
                actual='需要核对动作与测点',
                verdict='人工核查',
            )


def analyze(rows, draft):
    out = first.analyze(rows, draft)
    extra = list(guard_actions(draft, out['facts']))
    if not extra and not out['manual']:
        return out
    doc = Document(rows, draft, out['facts'])
    facts = [review_fact(doc, f) if f['verdict'] == '人工核查' else f for f in out['facts'] + extra]
    # A semantic result can add objections but cannot withdraw an existing one.
    for f in facts:
        if f['verdict'] == '矛盾或缺证' and f.get('semantic'):
            notes = out['reasons'].setdefault(f['section'], [])
            why = f['quote'] + ' · ' + f['actual']
            if why not in notes:
                notes.append(why)
    manual = sorted({f['section'] for f in facts if f['verdict'] == '人工核查'})
    flags = sorted(out['reasons'])
    out.update(
        facts=facts,
        local=flags,
        manual=manual,
        disposition='退回核证' if flags else '待人工解释' if manual else '未发现已知冲突，待主管复核',
    )
    return out


def review(rows, draft):
    return analyze(rows, draft)['reasons']


def audit_group(group, call):
    return first.audit_group(group, call, analyzer=analyze)
