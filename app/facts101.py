"""Point-scoped claims over first-inspection rows in mm. No model or test data."""

import re
import unicodedata
from decimal import Decimal as D

from review10 import CN, chinese, UNIT, NUM, fmt, um, STATE, OTHER, REL

# Preserve the boundary between a reference and a value before removing spaces.
REF = re.compile(
    r'(?:测点|点位|行号|第|m|行|点)(?P<index>\d{1,4})(?:个测点|个?[点行项号]|尺寸)?|(?P<ordinal>\d{1,3})号点'
)
DEC = r'\d+\.\d+'
ALL = re.compile(r'均|都|全部|全数|所有|各(?:尺寸|点|测点|项)|每个|首件合格')
REMAINDER = re.compile(r'其余|其他|剩余|另(?:外)?[0-9一二两三四五六七八九十]+[点处个项]')
QTY = re.compile(r'(' + NUM + r')(' + UNIT + r')')
OFFSET = re.compile(
    r'(?:距离?|相距|相差)([上下]限)(?:还差|尚差|差|仅差|相差|仅有|仅|还有|为|剩)?('
    + NUM
    + ')('
    + UNIT
    + ')'
)
SHORT = re.compile(r'(越限|超限|超差|超出|高出|低出|偏高|偏低|高|低)(' + NUM + ')(' + UNIT + ')')
NEAR = re.compile('最接近([上下]限)')
UNKNOWN = re.compile(
    r'丝|纳米|英寸|英尺|公尺|分米|\d(?:mil|in|nm|inch)|±|约为|大约|左右|两者之一|至少|至多|超过\d|不足\d|不到\d|不[高低]于\d|并非未|不是没有|并非不|若干|[~≈<>≥≤]|(?:^|[为值])[-+]\d'
)
EQUALITY = re.compile(r'([上下]限)(?:为|是|:|=)?(' + NUM + ')(' + UNIT + ')')
STATE_RX = re.compile(
    STATE.pattern.replace('并非|', '并非|非|')
    .replace('越界|', '不在限内|越界|')
    .replace('两限之间', '两限之间|上下限之间')
)
# "越下限" and "超下差" use the *lower* side, unlike "高于下限".
CMP = re.compile(
    REL.pattern.replace('贴着|', '越|顶到|贴着|')
    .replace('恰为|', '恰为|恰好在|')
    .replace('|多出|少了)?', ')?')
)


def norm(raw):
    t = unicodedata.normalize('NFKC', raw).lower()
    t = re.sub('第(' + CN + r')(?=[项点行号个、])', lambda m: '第' + chinese(m[1]), t)
    t = re.sub(
        r'(测点|点位|行号)(' + CN + r')(?=实测|为|处于|超|触|高|低|读数|在)',
        lambda m: m[1] + chinese(m[2]),
        t,
    )
    t = re.sub(
        r'(' + CN + r')点([零〇一二三四五六七八九]+)(?=\s*(?:' + UNIT + r'|$|[、触超高低]))',
        lambda m: chinese(m[1]) + '.' + chinese(m[2]),
        t,
    )
    t = re.sub(CN + r'(?=\s*(?:' + UNIT + r'|件|处|号点|%))', lambda m: chinese(m[0]), t)
    t = re.sub(r'(?<=\d)\s+(?=\d)', '=', t)
    t = re.sub(r'\s+', '', t)
    t = re.sub(r'(?<=\d)号(?=测点)', '号点', t)
    return (
        t.replace('超上差', '超上限')
        .replace('超下差', '超下限')
        .replace('没有越限', '未越限')
        .replace('均判', '均')
    )


def references(t):
    """Expand only explicit point lists. A decimal is never a list index."""

    def expand(m):
        return '、'.join('m' + v for v in re.findall(r'\d+', m[0]))

    t = re.sub(
        r'(?:第|测点|点位|m)\d{1,3}(?:[点行项]?[、和与及/](?:第|m|测点)?\d{1,3}(?![\d.]))+[点行项]?',
        expand,
        t,
    )
    return list(REF.finditer(t)), t


def pol(op, bound):
    if op in ('超', '超出', '越', '越过', '突破', '超越'):
        return -1 if bound == '下限' else 1
    if op in ('上越限', '上超差') or re.search('高|以上|之上|多|大于|超过', op):
        return 1
    if op in ('下越限', '下超差') or re.search('低|以下|之下|少|小于|不足|跌破', op):
        return -1
    return 0


def make(section, raw, kind, claim, actual, ok, i=None, **extra):
    return dict(
        section=section,
        quote=raw,
        field=kind,
        claim=claim,
        actual=actual,
        point=f'M{i:02}' if i is not None else '',
        source=f'首检原表第{i}行' if i is not None else '首检原表',
        verdict='相符' if ok is True else '矛盾或缺证' if ok is False else '人工核查',
        **extra,
    )


def tokens(t, unit):
    """Return disjoint typed spans. Offsets precede plain limit literals."""
    found = []
    if unit:
        t = re.sub(
            r'(?<![\d.])(' + DEC + r')(?![.\da-zμ]|毫米|厘米|微米|件|%)', lambda m: m[1] + unit, t
        )
    # Check the written limit and the difference separately.
    t = re.sub(r'([上下]限' + NUM + UNIT + r')共(?=\d)', r'\1超差', t)
    t = re.sub(r'比([上下]限)(' + NUM + UNIT + r')(高出|低出|高|低)', r'\1\2比\1\3', t)
    source = t

    def take(rx, kind, handler):
        nonlocal t
        rest = list(t)
        for match in rx.finditer(t):
            args = handler(match)
            if args is None:
                continue
            found.append((match.start(), kind, match[0], args))
            rest[match.start() : match.end()] = [' '] * len(match[0])
        t = ''.join(rest)

    def relation(m):
        op = m['post'] or m['pre'] or m['short']
        if op == '与' and not m[0].endswith(('相等', '持平', '一致', '齐平')):
            return
        if op in ('位于', '处于', '落在') and t[m.end() :].startswith(('以', '之')):
            return
        bound = m['bound'] or m['side'] or m['short'][0] + '限'
        direction = None if '差' in op and not m['short'] or op == '相距' else pol(op, bound)
        return bound, direction, um(m['num'], m['unit']) if m['num'] else None, bool(m['neg']), op

    take(NEAR, '最近', lambda m: (m[1],))
    take(OFFSET, '比较', lambda m: (m[1], None, um(m[2], m[3]), False, '距'))
    take(CMP, '比较', relation)
    take(EQUALITY, '限值', lambda m: (m[1], um(m[2], m[3])))
    take(
        SHORT,
        '越界差值',
        lambda m: None if m.start() and t[m.start() - 1] in '余度长' else (m[1], um(m[2], m[3])),
    )
    take(STATE_RX, '区间', lambda m: (m.lastgroup, bool(m['neg'])))
    take(QTY, '实测', lambda m: (um(m[1], m[2]),))
    return sorted(found), t, source


class Measurements:
    def __init__(self, rows, section=2):
        self.section = section
        self.all = list(range(1, len(rows) + 1))
        self.values = {i: tuple(D(x) * 1000 for x in rows[i - 1][:3]) for i in self.all}
        self.result = []
        self.reset()

    def reset(self):
        self.current = []
        self.mentioned = set()
        self.standalone = []
        self.pair = []
        self.recent = []
        self.last_quantity = None
        self.trailing = []
        self.only = False

    def add(self, field, claim, actual, ok, i=None, **info):
        if i in self.values:
            lo, hi, x = self.values[i]
            info.update(lowerUm=int(lo), upperUm=int(hi), readingUm=int(x))
            if not ok and field in ('上限', '下限', '区间'):
                if x < lo and field != '下限':
                    actual += '，实际低于下限' + fmt(lo - x)
                elif x > hi and field != '上限':
                    actual += '，实际高于上限' + fmt(x - hi)
        self.result.append(make(self.section, self.raw, field, claim, actual, ok, i, **info))

    def hold(self, why):
        self.add('待确认', self.raw, why, None)

    def check(self, i, kind, txt, args):
        a, b, x = self.values[i]
        if kind in ('实测', '限值'):
            v = args[-1]
            field = kind if kind == '实测' else args[0]
            actual = x if kind == '实测' else a if args[0] == '下限' else b
            self.add(
                field,
                fmt(v),
                fmt(actual),
                v == actual,
                i,
                claimedUm=format(v, 'f'),
                actualUm=int(actual),
            )
            self.last_quantity = v
            return
        if kind == '区间':
            k, neg = args
            state = 'outside' if x < a or x > b else 'edge' if x in (a, b) else 'inside'
            self.add(
                kind,
                txt,
                dict(outside='越限', edge='触限', inside='严格限内')[state],
                (state == k) != neg,
                i,
            )
            return
        if kind == '最近':
            dist = lambda r: abs(r[2] - r[0 if args[0] == '下限' else 1])
            gap = dist(self.values[i])
            best = min(map(dist, self.values.values()))
            self.add(kind, txt, '距离' + fmt(gap) + '，最近距离' + fmt(best), gap == best, i)
            return
        if kind == '越界差值':
            op, v = args
            if op in ('低', '低出', '偏低'):
                bound, sign = '下限', -1
            elif op in ('高', '高出', '偏高'):
                bound, sign = '上限', 1
            else:
                bound, sign = ('下限', -1) if x < a else ('上限', 1)
            neg = False
        else:
            bound, sign, v, neg, op = args
        limit = b if bound == '上限' else a
        delta = x - limit
        if sign is None and v is None:
            self.hold('缺少与限值的差值')
            return
        # With equality the number denotes the limit itself, not the gap.
        if v is not None and sign == 0:
            self.add(bound, fmt(v), fmt(limit), v == limit, i)
            self.last_quantity = v
            v = None
        elif (
            v is not None
            and v == limit
            and abs(delta) != limit
            and op in ('超', '越', '超出', '超过', '低于', '高于')
        ):
            has_value = any(f['field'] == '实测' and f['point'] == f'M{i:02}' for f in self.result)
            if has_value:
                self.add(bound, fmt(v), fmt(limit), True, i, interpretation='按已引用的限值核验')
            else:
                self.hold('请区分限值和差值')
            v = None
        ok = sign is None or (delta > 0) - (delta < 0) == sign
        if v is not None:
            self.last_quantity = v
            ok = ok and abs(delta) == v
        direction = {1: '高于', -1: '低于', 0: '等于', None: '相距'}[sign]
        actual = ('高于' if delta > 0 else '低于' if delta < 0 else '等于') + bound
        if delta:
            actual += fmt(abs(delta))
        self.add(
            bound,
            txt,
            actual,
            ok != neg,
            i,
            direction=direction,
            negated=neg,
            deltaUm=int(delta),
            claimedUm=format(v, 'f') if v is not None else None,
            boundUm=int(limit),
            measuredUm=int(x),
        )

    tokenize = staticmethod(tokens)

    def group(self, ids, t, explicit=False):
        ids = list(dict.fromkeys(ids))
        if any(i not in self.values for i in ids):
            self.add('测点引用', t, '测点不在首检原表', False)
            self.current = []
            self.recent = []
            return
        if explicit:
            self.last_quantity = None
            self.mentioned.update(ids)
            self.pair = ids if len(ids) == 2 else []
            self.current = ids
        if not t.strip('、中和与及'):
            if explicit and self.only:
                self.hold('排他限定缺少可核实的判据')
                self.only = False
            return
        parts, rest, expanded = self.tokenize(t, self.unit)
        if not parts and OTHER.search(t):
            parts = self.recent
            if not parts:
                self.hold('找不到可沿用的前句结论')
                return
        if not parts:
            if not re.fullmatch(
                r'首检表?|首件|问题描述|测量|无异常|暂无异常|情况说明|已记录|待核实', t
            ):
                self.hold('无法解释测量陈述，请核原句')
            self.recent = []
            return
        if not ids:
            self.hold('缺少唯一对应的测点')
            self.recent = []
            return
        leftover = re.sub(r'(?:(?:其余|剩余|另|共)?\d+(?:个)?(?:测点|点|处|项))', '', rest)
        if re.search(r'\d|[高低超差]约|上下浮动', leftover):
            self.hold('存在未绑定的数量或未知单位')
        if re.search('接近|附近|略高|略低', t) and not NEAR.search(t):
            self.hold('未指定接近或偏离的阈值')
        if (
            len(ids) > 1
            and any(k == '实测' for _, k, _, _ in parts)
            and not re.search('均为|均实测|都为|各为', t)
        ):
            self.hold('多个测点的读数未一一对应')
            return
        self.recent = [z for z in parts if z[1] in ('区间', '比较', '越界差值')]
        for pos, kind, txt, args in parts:
            if kind == '实测' and re.search(r'(?:即|折合|相当于|换算为|\(即?|\(约)$', expanded[:pos]):
                if self.last_quantity is None:
                    self.hold('换算前的量值不明')
                else:
                    self.add(
                        '单位换算', fmt(args[0]), fmt(self.last_quantity), args[0] == self.last_quantity
                    )
                continue
            targets = ids
            if kind in ('区间', '比较') and self.trailing:
                targets = list(dict.fromkeys(self.trailing + ids))
            for i in targets:
                self.check(i, kind, txt, args)
            if self.only and kind in ('区间', '比较'):
                if kind == '区间':
                    k, neg = args

                    def matches(a, b, x):
                        state = 'outside' if x < a or x > b else 'edge' if x in (a, b) else 'inside'
                        return (state == k) != neg

                else:
                    bound, sign, value, neg, _ = args

                    def matches(a, b, x):
                        d = x - (b if bound == '上限' else a)
                        return (
                            (sign is None or (d > 0) - (d < 0) == sign)
                            and (value is None or abs(d) == value)
                        ) != neg

                other = [i for i, v in self.values.items() if i not in targets and matches(*v)]
                if other:
                    self.add(
                        '排他范围',
                        '仅指定测点' + txt,
                        '另有符合此条件的测点 ' + ','.join(f'M{i:02}' for i in other),
                        False,
                    )
                self.only = False
        self.current = ids

    def clause(self, raw, unit='mm'):
        self.raw = raw
        t = norm(raw)
        if not t:
            return
        self.unit = unit
        if re.search(r'\d+\.\d+(?:公斤|英里|米(?!米)|公分|里米|毫升|千米|%|件)', t):
            self.hold('该量值不是已支持的长度单位')
            self.reset()
            return
        if re.fullmatch(
            r'首(?:件|检表?)[\u4e00-\u9fa5]{0,12}(?:[一二两三四五六七八九十]+|\d+)(?:个)?测?点(?:同规格)?[:：]?',
            t,
        ):
            return
        if re.fullmatch('未见异常|无异常|没有异常|未发现异常', t):
            t = '全部限内'
        if '略超' in t:
            t = t.replace('略超', '越限')
        if re.search('最小|最大', t) and '、' in t:
            pairs = re.findall(r'(最小|最大)(?:值|为|是)*(' + NUM + ')(' + UNIT + r')?', t)
            if (
                len(pairs) == 2
                and len({x[0] for x in pairs}) == 2
                and not re.search('限内|越限|超差|触限', t)
            ):
                for name, val, u in pairs:
                    v = um(val, u or unit)
                    actual = (max if name == '最大' else min)(row[2] for row in self.values.values())
                    self.add(name, fmt(v), fmt(actual), v == actual)
                return
        # A free-standing integer has no reliable scale. Only decimal dimensions
        # inherit the declared report unit, never a prior measurement's suffix.
        threshold = re.fullmatch(
            r'(?:距离?|与)([上下]限)(至少|至多)(?:相?差|为|还有)?('
            + NUM
            + ')('
            + UNIT
            + r')?(?:\(即?('
            + NUM
            + ')('
            + UNIT
            + r')\))?',
            t,
        )
        if threshold:
            side, op, q, u, eq, eu = threshold.groups()
            if not u and '.' not in q:
                self.hold('差值整数未写单位')
                return
            target = um(q, u or unit)
            if eq:
                self.add('单位换算', fmt(um(eq, eu)), fmt(target), um(eq, eu) == target)
            ids = self.current or (self.all if len(self.all) == 1 else [])
            if not ids:
                self.hold('未指定差值作用范围')
                return
            for i in ids:
                lo, hi, x = self.values[i]
                gap = abs(x - (hi if side == '上限' else lo))
                self.add('距离阈值', t, fmt(gap), gap >= target if op == '至少' else gap <= target, i)
            return
        if (
            UNKNOWN.search(t)
            or re.search(r'\d+\.\d+\.(?=\d)|\d+(?:\.\d+)?(?:mm|μm|um|cm)?[至到~]\d', t)
            and '限内' not in t
        ):
            self.hold('近似、单位、范围或否定关系不明确')
            self.reset()
            return
        t = re.sub(r'在?(' + DEC + ')至(' + DEC + ')限内', r'下限\1上限\2限内', t)
        t = re.sub(
            r'(?:各|均)?(?:需|须|应|得|待)(?:先|再)?(?:隔离并?|安排|进行)?(?:复测|复验|重测|复检|复核|补测)(?:确认)?$',
            '',
            t,
        )
        if (
            not t
            or t in ('均', '都', '两处均', '触限并非越限', '触限不等于越限')
            or re.fullmatch(r'(?:[一二两三四五六七八九十]+|\d+)个?(?:测点中|处均|点均)', t)
        ):
            return
        if t.startswith('即') and QTY.search(t):
            self.group(self.current, t)
            return
        refs, t = references(t)
        if not refs and '、' in t:
            seq = re.search(r'((?:' + DEC + r'(?:' + UNIT + r')?、)+' + DEC + r'(?:' + UNIT + r')?)', t)
            if seq:
                vals = seq[1].split('、')
                if len(vals) != len(self.all) or not re.search(r'首件|首检|测点|实测|依次|分别', t):
                    self.hold('数列与原表没有一一对应的行号')
                    return
                for i, v in enumerate(vals, 1):
                    self.group([i], '实测' + v, True)
                t = t[seq.end() :]
                if not t:
                    return
        parallel = re.search(r'分别(?:触及?|等于)([上下])限?、(?:触及?|等于)?([上下])限', t)
        if parallel and len(refs) == 2:
            for ref, side in zip(refs, parallel.groups()):
                self.group([int(ref['index'] or ref['ordinal'])], '触' + side + '限', True)
            return
        if refs and re.search('分别|依次', t):
            tail = re.split('分别|依次', t)[-1]
            vals = re.findall(DEC + '(?:' + UNIT + ')?', tail)
            if len(vals) == len(refs) and re.fullmatch(
                r'(?:实测|测得|为|是|:)*(?:' + DEC + '(?:' + UNIT + r')?、?)+', tail
            ):
                for ref, v in zip(refs, vals):
                    self.group([int(ref['index'] or ref['ordinal'])], '实测' + v, True)
                return
        if '分别' in t or '依次' in t:
            self.hold('多项陈述需核对一一对应关系')
            return
        self.trailing = []
        if refs:
            prefix = t[: refs[0].start()]
            if re.search('仅|只有|唯有', prefix):
                self.only = True
                self.mentioned.clear()
            if re.search('限内|合格|触限|越限|超差|上限|下限|越界|公差', prefix):
                self.group(self.all if ALL.search(prefix) else self.current, prefix)
            elif re.search(r'\d+\.\d+', prefix):
                self.hold('测点之前存在未绑定读数')
            pending = []
            for j, ref in enumerate(refs):
                i = int(ref['index'] or ref['ordinal'])
                pending.append(i)
                stop = refs[j + 1].start() if j + 1 < len(refs) else len(t)
                chunk = t[ref.end() : stop]
                if j + 1 < len(refs) and not chunk.strip('、和与及/'):
                    continue
                if re.search('前者|后者', chunk) and len(pending) == 2:
                    self.pair = pending[:]
                    self.mentioned.update(pending)
                    self.group([pending[0 if '前者' in chunk else 1]], chunk)
                else:
                    self.group(pending, chunk, True)
                if re.search('限内|越限|触限|超差|[上下]限', chunk):
                    self.standalone = []
                else:
                    self.standalone.extend(pending)
                if chunk.endswith(('、', '和', '及', '与', '/')) and not re.search(
                    '限内|越限|触限|超差|[上下]限', chunk
                ):
                    self.trailing.extend(pending)
                else:
                    self.trailing = []
                pending = []
        else:
            if REMAINDER.search(t):
                ids = [i for i in self.all if i not in self.mentioned]
                count = re.search(r'(?:(?:另|其余|剩余)(\d+)(?:个)?[处点项])', t)
                if count and len(ids) != int(count[1]):
                    self.hold('剩余测点的数量与已引用范围不一致')
                    return
            elif '前者' in t or '后者' in t:
                ids = [self.pair[0 if '前者' in t else 1]] if self.pair else []
            elif (
                ALL.search(t)
                and len(self.standalone) > 1
                and set(self.standalone) != set(self.all)
                and len(self.mentioned) == len(self.all)
                and not re.search('所有|各点|全|每个', t)
            ):
                self.hold('请明确“均”指最近列举的测点还是整张表')
                return
            elif ALL.search(t) or re.fullmatch(r'(?:首件|当前|本单)?(?:无|没有|未)超差', t):
                ids = self.all
            else:
                ids = self.current or (self.all if len(self.all) == 1 else [])
            self.group(ids, t)
            if self.recent:
                self.standalone = []
