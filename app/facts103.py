"""Measurement statements: anchor the subject, bind typed quantities, compare to source.
No document identifiers or predicted labels enter this module.
"""

from dataclasses import dataclass
import re
import unicodedata

from facts101 import (
    Measurements as Core,
    tokens,
    norm,
    references,
    REF,
    UNIT,
    NUM,
    DEC,
    CN,
    chinese,
    um,
    fmt,
    REMAINDER,
    ALL,
    UNKNOWN,
)

V = rf'{NUM}(?:{UNIT})?'
SIDE = r'[上下]限'
GROUP = re.compile(r'全表|各点|各测点|所有|全部测点|全件|整件|每个|各项|首件合格')
STATUS = r'限内|触限|越限|超差|超限'
COUNT = rf'(?:\d+|{CN})'
COUNT_STATUS = re.compile(
    rf'({COUNT})个?(?:测点|处|点|项)(?:为|属)?({STATUS})|({STATUS})(?:共|有|各)?({COUNT})个?(?:测点|处|点|项)'
)
INDEX = rf'(?:\d{{1,3}}|{CN})'
ORDINAL = re.compile(
    rf'(?:第|头)({INDEX})(?:个)?(?:测点|点位|号点|行|项|处|点|孔|根|片|个)|(?<![\d.])({INDEX})号(?:测点|点位|点)?'
)
SERIES = re.compile(
    rf'(?<![.\d点零〇一二三四五六七八九十两百千万])(?:第|测点|点位)?({INDEX}(?:[、和与及](?:第)?{INDEX})+)(?:个)?(?:测点|点位|行|处|点|项|号点?)'
)
RANGE = re.compile(rf'第({INDEX})(?:至|到|~)第?({INDEX})(?:个)?(?:测点|行|处|点|项)')
LIST = re.compile(rf'{DEC}(?:{UNIT})?(?:[、和与及]{DEC}(?:{UNIT})?)+')


def idx(t):
    return chinese(t) if not t.isdigit() else t


# An explicit cardinality is a predicate over rows, not a reference to row N.
POP = rf'(?:(?:本件|全表|该件|首件|表内|其中|总共|合计|一共|整表|总计|共|本次|共有|仅有|只有|仅|有|共计|恰有|正好有|刚好有|中|里|的|计|为|是|正好|恰好){{0,5}})'
GROUP_SIZE = re.compile(
    rf'(?:本件|首件|首检|全表|这|该件|本表)?(?:共计|一共|有|共|共有|合计|总计)?({COUNT})个?(?:测点|点|处|行)(?:中|里|之中)?[:：]?'
)
CARDINAL = rf'({COUNT})个?(?:测点|点|行|处|项)'
PRED = r'(?:与|和|正好|恰好|刚好|恰|严格|在|均|都|是|为|属于|有|落在|处于|正|的)*(?:(?:高于|超过|超出|超|低于|小于|等于|触及|触|达到|贴着|贴)[上下]限|[上下]限(?:相等|齐平|一致)|越限|超差|超限|触限|限内|合格|限外|不合格)'
# Match the entire assertion. A point-scoped statement must not become a table total.
COUNT_FIRST = re.compile(rf'{POP}{CARDINAL}({PRED})(?:的)?')
PRED_FIRST = re.compile(rf'{POP}({PRED})(?:的)?(?:测点|点)?{POP}({COUNT})个?(?:测点|点|行|处|项)?')


def predicate_value(claim, lo, hi, x):
    if '上限' in claim or '下限' in claim:
        side = hi if '上限' in claim else lo
        if re.search('低于|小于', claim):
            return x < side
        if re.search('高于|超过|超出|超', claim):
            return x > side
        return x == side
    if '触限' in claim:
        return x in (lo, hi)
    if '不合格' in claim:
        return not lo < x < hi
    if '限内' in claim or '合格' in claim:
        return lo < x < hi
    return x < lo or x > hi


def anchor(raw):
    """Protect point numbers before parsing decimals, including Chinese ordinals."""
    t = unicodedata.normalize('NFKC', raw).lower()
    t = re.sub(
        '(?:最低|最小)(?:允许|容许)(?:值|尺寸|读数|限值)|允许下限|公差下限|下限值', '下限', t
    )
    t = re.sub(
        '(?:最高|最大)(?:允许|容许)(?:值|尺寸|读数|限值)|允许上限|公差上限|上限值', '上限', t
    )
    t = t.replace('上界', '上限').replace('下界', '下限')

    def rng(m):
        x, y = idx(m[1]), idx(m[2])
        if x.isdigit() and y.isdigit() and 1 <= int(x) <= int(y) <= 12:
            return '、'.join('m' + str(i) for i in range(int(x), int(y) + 1)) + '='
        return 'm0='

    t = re.sub(r'第(' + INDEX + r')号测点', r'第\1测点', t)
    # Normalize referential words before reducing ordinals to mN.
    t = re.sub('压线', '触限', t)
    t = re.sub('剩下的?|余下的?|其余的|剩余的', '其余', t)
    t = re.sub(
        '(?:不能|不应|不可|不得)(?:算|算作|视作|视为|判成|算成|写成)(?:严格)?限内', '并非限内', t
    )
    t = t.replace('在限外', '越限').replace('处于限外', '越限')
    t = re.sub('([高低])了(?=[0-9零一二三四五六七八九十])', r'\1', t)
    t = re.sub(
        r'(\d)(mm|cm)(?=\d+(?:微米|μm|um))',
        lambda m: m[1] + ('毫米' if m[2] == 'mm' else '厘米'),
        t,
    )
    t = RANGE.sub(rng, t)

    def seq(m):
        return '、'.join('m' + idx(v) for v in re.findall(INDEX, m[1])) + '='

    t = SERIES.sub(seq, t)
    t = ORDINAL.sub(lambda m: 'm' + idx(m[1] or m[2]) + '=', t)
    t = re.sub(
        r'(?:测点|点位|行号)(' + INDEX + r')(?=实测|直径|厚度|尺寸|为|读数|在|触|越|高|低|$)',
        lambda m: 'm' + idx(m[1]) + '=',
        t,
    )
    t = re.sub(r'=(?!\s*[0-9零〇一二三四五六七八九十])', '', t)
    t = re.sub(
        r'(' + CN + r')点([零〇一二三四五六七八九]+)(?=[与和、])',
        lambda m: chinese(m[1]) + '.' + chinese(m[2]),
        t,
    )
    return norm(re.sub(r'(?<![a-z])mm(?=\d+、m)', 'm', t))


def quantity(text, unit):
    m = re.fullmatch(rf'({NUM})({UNIT})?', text)
    if not m or (not m[2] and '.' not in m[1]):
        return None
    return um(m[1], m[2] or unit)


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    role: str
    text: str
    args: tuple


# Longest semantic constructions are reserved before the ordinary numeric scanner.
BAND = re.compile(rf'(?:公差带(?:宽度?)?|公差宽度|带宽)(?:为|是|:|=)?({V})')
INTERVAL = re.compile(
    rf'(?P<head>上下限|下上限|限带|公差带|范围|位于|在|介于|共用|都用|区间)(?:分别为|均为|为|是|:|=)?(?P<a>{V})(?:到|至|与|和|/|~)(?P<b>{V})(?P<tail>之间|范围内|内|正中间|正中)?'
)
RELATIVE = re.compile(
    rf'(?P<pre>超出|超过|越过|超|高出|高于|低于|低过|大于|小于|距|距离|离|与|比|较)?(?P<side>{SIDE})(?P<bound>{NUM}(?:{UNIT}|(?![.\d])))?(?:还|仅|只|也|尚|又)?(?P<post>小|大|高出|低出|低|高|多|少|相差|差值为|差|达|共|是|还有|仅剩|只有|仅有|为)?(?P<gap>{V})(?![.\d])'
)
SHORT_OFFSET = re.compile(
    rf'(?:仅|略|已)?(超出|超过|超|越限|超差|超限|留余量|余量|差值|偏差|剩余裕量)(?:为|是|:)?({V})'
)
EXTRA = re.compile(rf'(?:[（(]?(?:也就是|即|折合|相当于|换算为|合计为|合)|[(])({NUM}{UNIT})')
LITERAL = re.compile(rf'({SIDE})(?:为|是|:|=)({V})')
BOTH = re.compile(rf'距(?:上下限|两端|两侧)(?:均|各|都)?(?:为)?({V})')


def typed(t, unit):
    """Return non-overlapping semantic roles. Never use the source value to pick a role."""
    out = []
    free = list(t)

    def take(pattern, parse):
        for m in pattern.finditer(''.join(free)):
            result = parse(m)
            if not result:
                continue
            for role, args in result:
                out.append(Span(m.start(), m.end(), role, m[0], args))
            free[m.start() : m.end()] = ' ' * len(m[0])

    def q(v):
        return quantity(v, unit)

    def interval(m):
        suffix = re.search(UNIT + '$', m['b'])
        a, b = quantity(m['a'], suffix[0] if suffix else unit), q(m['b'])
        if m['head'] == '下上限':
            a, b = b, a
        items = [('限值', ('下限', a)), ('限值', ('上限', b))]
        if m['tail'] in ('正中间', '正中'):
            items.append(('中点', ()))
        elif m['tail'] or m['head'] in ('位于', '介于', '在'):
            items.append(('区间', ('inside', False)))
        return items

    def relative(m):
        side, pre, post = m['side'], m['pre'], m['post']
        if m.start() and t[m.start() - 1] in '不未非无':
            return
        if not (pre or post):
            return
        # Avoid a regex splitting one decimal into a bound and a delta.
        b = m['bound']
        if b and not post and not re.search(UNIT + r'$', b):
            return
        if m.end() < len(t) and t[m.end()] in '.0123456789':
            return
        if not pre and post in ('为', '是'):
            return
        if pre == '与' and not post:
            return
        if pre in ('比', '较') and not post:
            return
        if pre in ('超', '超出', '超过', '越过'):
            sign = 1 if side == '上限' else -1
        elif pre in ('高于', '高出', '大于') or post in ('高', '高出', '大', '多'):
            sign = 1
        elif pre in ('低于', '低过', '小于') or post in ('低', '低出', '小', '少'):
            sign = -1
        else:
            sign = None
        items = [('限值', (side, q(b)))] if b else []
        op = (
            pre
            if not post
            and not b
            and pre in ('超', '超出', '超过', '低于', '高于')
            and '.' in m['gap']
            else '差值'
        )
        items.append(('比较', (side, sign, q(m['gap']), False, op)))
        return items

    take(BAND, lambda m: [('带宽', (q(m[1]),))])
    take(INTERVAL, interval)
    take(BOTH, lambda m: [('比较', (s, None, q(m[1]), False, '距离')) for s in ('上限', '下限')])
    take(LITERAL, lambda m: [('限值', (m[1], q(m[2])))])
    take(RELATIVE, relative)

    def short(m):
        if m.start() and t[m.start() - 1] in '否未不无非':
            return
        op = m[1]
        return [
            (
                '余量' if '余' in op else '差额' if op in ('差值', '偏差') else '越界差值',
                (op, q(m[2])),
            )
        ]

    take(SHORT_OFFSET, short)
    take(EXTRA, lambda m: [('换算', (q(m[1]),))])
    return out, ''.join(free)


class Measurements(Core):
    def reset(self):
        super().reset()
        self.cohort = []
        self.difference = None
        self.history = []
        self.active = []
        self.last_relation = None

    def add(self, field, claim, actual, ok, i=None, **info):
        super().add(field, claim, actual, ok, i, **info)
        self.result[-1]['quote'] = self.original
        self.result[-1]['scope'] = list(self.active)

    @property
    def original(self):
        return getattr(self, '_original', self.raw)

    def tokenize(self, t, unit):
        spans, _ = typed(t, unit)
        # Keep original offsets even when adding an inherited unit to a decimal.
        if not spans:
            return tokens(t, unit)
        parts = []
        residual = []
        cursor = 0

        def fill(end):
            if end <= cursor:
                return
            basic, left, _ = tokens(t[cursor:end], unit)
            parts.extend((cursor + pos, k, w, a) for pos, k, w, a in basic)
            residual.append(left)

        for span in sorted(spans, key=lambda z: z.start):
            fill(span.start)
            parts.append((span.start, span.role, span.text, span.args))
            cursor = span.end
        fill(len(t))
        return parts, ''.join(residual), t

    def check(self, i, kind, txt, args):
        lo, hi, x = self.values[i]
        if kind == '换算':
            if self.last_quantity is None:
                self.hold('换算缺少原始数值')
            else:
                self.add(
                    '单位换算',
                    fmt(args[0]),
                    fmt(self.last_quantity),
                    args[0] == self.last_quantity,
                    i,
                )
            return
        if kind == '中点':
            self.add(kind, txt, fmt((lo + hi) / 2), 2 * x == lo + hi, i)
            return
        if kind == '带宽':
            span = hi - lo
            if args[0] is None:
                self.hold('带宽缺少单位')
            else:
                self.add(
                    '公差带宽',
                    fmt(args[0]),
                    fmt(span),
                    span == args[0],
                    i,
                    actualUm=int(span),
                    claimedUm=str(args[0]),
                )
            self.last_quantity = args[0]
            return
        if kind in ('差额', '余量'):
            if self.last_relation and self.last_relation[0] == i:
                side = self.last_relation[1]
            elif kind == '余量' and lo < x < hi:
                side = '上限' if hi - x < x - lo else '下限'
            elif x > hi or x < lo:
                side = '上限' if x > hi else '下限'
            else:
                self.hold('未给出差值基准')
                return
            kind, args = '比较', (side, None, args[-1], False, '差值')
        if (
            kind in ('限值', '越界差值')
            and args[-1] is None
            or kind == '比较'
            and args[2] is None
            and args[-1] in ('距离', '差值')
        ):
            self.hold('整数未注明长度单位')
            return
        if kind == '比较':
            self.last_relation = (i, args[0])
        if kind == '实测':
            self.last_relation = None
        super().check(i, kind, txt, args)

    def group(self, ids, t, explicit=False):
        self.active = list(dict.fromkeys(ids))
        if explicit:
            self.last_relation = None
            self.cohort = list(dict.fromkeys(self.cohort + ids))
            self.history.extend(ids)
        if re.fullmatch(
            r'(?:首件|本件|共)?(?:\d+|[一二三四五六七八九十两]+)个?(?:处|点|测点)(?:中|为.{1,6})?[:：]?',
            t,
        ):
            return
        if not ids and BAND.search(t):
            if len({b - a for a, b, _ in self.values.values()}) == 1:
                ids = self.all
        if (
            re.search('一上一下|一高一低|一低一高|一下一上', t)
            and len(ids) == 2
            and all(i in self.values for i in ids)
        ):
            signs = {int(x > b) - int(x < a) for a, b, x in (self.values[i] for i in ids)}
            self.add(
                '相反越限',
                t,
                '一高一低' if signs == {-1, 1} else '原表不支持一高一低',
                signs == {-1, 1},
            )
            t = re.sub('一上一下|一高一低|一低一高|一下一上', '', t).strip('=')
        return super().group(ids, t, explicit)

    def count_states(self, t):
        matches = list(COUNT_STATUS.finditer(t))
        if not matches:
            return False
        if not (len(matches) > 1 or re.search('全表|合计|总计|共有|总共|共计|整体|共\\d', t)):
            return False
        rest = COUNT_STATUS.sub('', t)
        if re.search(r'\d|m\d|未|不|仅|均|其余|剩余|其他|至少|最多', rest):
            return False
        for m in matches:
            count = idx(m[1] or m[4])
            category = m[2] or m[3]
            pred = {'限内': lambda a, b, x: a < x < b, '触限': lambda a, b, x: x in (a, b)}.get(
                category, lambda a, b, x: x < a or x > b
            )
            actual = sum(pred(*row) for row in self.values.values())
            self.add('状态数量', m[0], f'{category}{actual}处', str(actual) == count)
        return True

    def compound(self, t, unit):
        """Bind both operands before single-point fallback. Keep the original quote."""
        direct = re.fullmatch(
            r'm(\d+)(?:的)?(?:实测值?|读数)?(?:比|较)m(\d+)(?:的)?(?:实测值?|读数)?(多|少|大|小|高|低|长|短|厚|薄)(?:了|出)?('
            + V
            + ')',
            t,
        )
        if direct:
            i, j = int(direct[1]), int(direct[2])
            self.group([i, j], '', True)
            if i in self.values and j in self.values:
                val = quantity(direct[4], unit)
                if val is None:
                    self.hold('测点差缺少长度单位')
                else:
                    sign = 1 if direct[3] in '多大高长厚' else -1
                    delta = self.values[i][2] - self.values[j][2]
                    self.add(
                        '测点有向差',
                        t,
                        f'M{i:02} − M{j:02} = ' + fmt(delta),
                        sign * delta > 0 and delta == sign * val,
                        i,
                        referencePoint=j,
                        deltaUm=int(delta),
                    )
            return True

        both = re.fullmatch(
            r'(?:m(\d+))?(?:距|离|距离)([上下])限?[、和及与]?([上下])限(?:的距离)?(?:分别|依次)(?:为|是)?('
            + V
            + r')[、和及与]('
            + V
            + r')',
            t,
        )
        if both:
            ids = [int(both[1])] if both[1] else self.current
            if len(ids) != 1 or both[2] == both[3]:
                self.hold('无法分别绑定两端距离')
                return True
            self.group(ids, '', bool(both[1]))
            i = ids[0]
            suffix = re.search(UNIT + '$', both[5])
            if i in self.values:
                for side, v in zip(both.group(2, 3), both.group(4, 5)):
                    value = quantity(
                        v + suffix[0] if suffix and not re.search(UNIT + '$', v) else v, unit
                    )
                    self.check(i, '比较', both[0], (side + '限', None, value, False, '距离'))
            return True

        exclude = re.fullmatch(r'除(?:了)?(m\d+(?:[、与及和]m\d+)*)(?:之|以)?外', t)
        if exclude:
            ids = [int(p) for p in re.findall(r'\d+', exclude[1])]
            self.mentioned.clear()
            self.group(ids, '', True)
            return True
        scoped = re.fullmatch(
            r'(?:上述|这|以上|该)(' + COUNT + r')个?(?:测点|点|行|处)(?:全都|均|都)?(.+)', t
        )
        if scoped and len(self.current) > 1:
            ids = self.current[:]
            self.active = ids
            self.add('所指测点数', scoped[1], str(len(ids)), idx(scoped[1]) == str(len(ids)))
            self.group(ids, scoped[2])
            return True
        return False

    def contextual(self, t, unit):
        # Derive the role from the verb and its operands, not from numeric agreement.
        t = re.sub(
            r'^(?:实测值?|读数|测量值)(?:为)?(' + V + r')(?:对应|来自|属于)(?:的是)?(m\d+)$',
            r'\2实测\1',
            t,
        )
        t = re.sub(r'往上冒了?(?=\d)', '高于上限', t)
        t = re.sub(
            r'(?:再|还要)?(?:增加|增大|加上|加|增)(' + V + r')(?:才|就)?(?:达到|到|达)([上下]限)',
            r'低于\2\1',
            t,
        )
        t = re.sub(
            r'(?:再|还要)?(?:减少|减小|减去|减)(' + V + r')(?:才|就)?(?:达到|到|达)([上下]限)',
            r'高于\2\1',
            t,
        )
        t = re.sub(
            r'(?:还|尚)?(?:没|没有|未)(?:碰到|达到|到达|触及)([上下]限)',
            lambda m: '低于上限' if m[1] == '上限' else '高于下限',
            t,
        )
        t = re.sub(r'(?:不属于|不在|不算|并不处于|并未落在)(?:严格)?限内', '并非限内', t)
        t = re.sub(r'最后一(?:个)?(?:测点|处|行|点)', f'm{len(self.all)}=', t)
        if self.difference:
            i, side = self.difference
            self.difference = None
            gap = re.fullmatch(r'(?:为|得到|结果为|等于|得|是)([+-]?)(%s)' % V, t)
            if gap and i in self.values:
                v = quantity(gap[2], unit)
                if v is None:
                    self.hold('差值缺少长度单位')
                else:
                    if gap[1] == '-':
                        v = -v
                    lo, hi, x = self.values[i]
                    b = hi if side == '上限' else lo
                    self.add(
                        '有向差值',
                        fmt(v),
                        fmt(x - b),
                        v == x - b,
                        i,
                        measuredUm=int(x),
                        boundUm=int(b),
                        deltaUm=int(x - b),
                    )
                return ''
            self.hold('前句差值缺少可核对的结果')
        op = re.fullmatch(r'm(\d+)(?:的)?(?:读数|实测值?|实际值|实测尺寸)(?:减去|减)([上下]限)', t)
        if op:
            i = int(op[1])
            self.group([i], '', True)
            self.difference = (i, op[2])
            return ''
        t = re.sub(r'(?:距离?|离)([上下]限)(?:还)?有(' + V + ')的?(?:余量|裕量)', r'距\1\2', t)
        t = re.sub(
            r'(?:还|尚)?差(' + V + r')(?:才|就)?(?:到|达|达到)([上下]限)',
            lambda m: m[2] + ('低' if m[2] == '上限' else '高') + m[1],
            t,
        )
        t = re.sub(r'(超过|高于|低于|小于|大于)(' + V + r')的([上下]限)', r'\3为\2且\1\3', t)
        if re.fullmatch('偏[高低]', t) and self.last_relation:
            i, side = self.last_relation
            if i in self.current:
                self.group([i], ('高于' if t == '偏高' else '低于') + side)
                return ''
        t = re.sub(r'^全表仅(?=\d+处|[一二三四五六七八九十]处)', '全表', t)
        counts = re.fullmatch(
            r'((?:超出?|高于)上限|低于下限)(?:和((?:超出?|高于)上限|低于下限))?的(?:各)?有?('
            + COUNT
            + r')个?(也没有)?',
            t,
        )
        if counts:
            num = 0 if counts[4] else idx(counts[3])
            for side in counts[1], counts[2]:
                if not side:
                    continue
                expected = sum(
                    x > hi if '上' in side else x < lo for lo, hi, x in self.values.values()
                )
                self.add(
                    '方向数量',
                    side + str(num) + '个',
                    side + str(expected) + '个',
                    str(expected) == str(num),
                )
            return ''
        return t

    def listed(self, t, refs, points, unit):
        if len(points) < 2 or re.search(DEC, t[: refs[-1].end()]):
            return False
        body = t[refs[-1].end() :]
        gap = re.fullmatch(r'(?:的)?(?:实测值?|读数|实际值)?(?:相差|差值为|差了)(' + V + r')', body)
        if len(points) == 2 and gap and all(i in self.values for i in points):
            a, b = points
            d = abs(self.values[a][2] - self.values[b][2])
            v = quantity(gap[1], unit)
            self.group(points, '', True)
            self.add('测点间距', t, fmt(d), v == d if v is not None else None)
            return True
        seq = re.fullmatch(
            r'(?:的)?(?:实测值?|读数|实际值)?(?:分别|依次)(?:为|是|实测|读数为)?('
            + LIST.pattern
            + r')',
            body,
        )
        if not seq:
            return False
        vals = re.split('[、和与及]', seq[1])
        if len(vals) != len(points) or len(set(points)) != len(points):
            self.hold('点号和读数无法一一对应')
            return True
        suffix = re.search(UNIT + '$', vals[-1])
        shared = suffix[0] if suffix and not any(re.search(UNIT, v) for v in vals[:-1]) else ''
        for i, v in zip(points, vals):
            self.group([i], '实测' + v + ('' if re.search(UNIT, v) else shared), True)
        self.pair = points if len(points) == 2 else []
        self.current = points[:]
        return True

    def clause(self, raw, unit='mm'):
        self._original = self.raw = raw
        self.unit = unit
        self.active = []
        t = self.contextual(anchor(raw), unit)
        if not t:
            return
        t = re.sub('(?:不能|不可|不得|不应)(?:写|说|记|判|算)(?:成|为|作)', '并非', t)
        t = t.replace('略超上限', '超上限').replace('略超下限', '超下限')
        t = re.sub(r'贴(?=[上下]限)', '贴着', t)
        t = re.sub('比([上下]限)还?小', r'比\1低', t)
        t = re.sub('比([上下]限)还?大', r'比\1高', t)
        t = re.sub('(?:已)?超(?=\\d)', '越限', t)
        if re.search(
            r'(?:丝|英寸|英尺|公斤|千米|纳米|公分|毫升|\d(?:kg|inch|nm|mil)|±|大约|约为|左右|[≈<>≥≤])',
            t,
        ):
            self.hold('单位、精度或比较符号需核实')
            self.reset()
            return
        if self.compound(t, unit):
            return
        total = GROUP_SIZE.fullmatch(t)
        if total:
            self.add(
                '测点总数', t, str(len(self.all)) + '个测点', idx(total[1]) == str(len(self.all))
            )
            return
        t = re.sub(
            r'^('
            + POP
            + ')('
            + COUNT
            + r')个?(越限|超差|超限|触限|限内|高于上限|低于下限)(?:的)?(?:测点|点|项|行|处)$',
            r'\1\2个测点\3',
            t,
        )
        first = COUNT_FIRST.fullmatch(t)
        last = PRED_FIRST.fullmatch(t)
        if first or last:
            qty, pred = first.groups() if first else last.groups()[::-1]
            actual = [i for i, row in self.values.items() if predicate_value(pred, *row)]
            self.active = self.all
            self.add(
                '状态数量',
                t,
                f'{len(actual)}处，符合行号 ' + ('、'.join(f'M{i:02}' for i in actual) or '无'),
                idx(qty) == str(len(actual)),
                matchingPoints=actual,
            )
            return
        segment = re.match(r'^(前|后)(' + COUNT + r')(?:个)?(?:测点|点|处|行)', t)
        if segment:
            count = idx(segment[2])
            if not count.isdigit() or not 1 <= int(count) <= len(self.all):
                self.hold('测点数超出原表范围')
                return
            selected = self.all[: int(count)] if segment[1] == '前' else self.all[-int(count) :]
            self.group(selected, t[segment.end() :], True)
            return
        if re.search(r'(?:^|[:：])(?:[^\d]*?)?(?:头一个|中间那个)', t):
            t = t.replace('头一个', 'm1=')
            if len(self.all) % 2:
                t = t.replace('中间那个', f'm{len(self.all)//2+1}=')
        t = t.replace('超了上限', '超上限').replace('压着', '触').replace('压到', '触')
        t = re.sub('(?:恰达|恰等)(?=[上下]限)', '等于', t)
        t = t.replace('范围里', '范围内').replace('上下限之内', '上下限之间')
        t = t.replace('比下限短', '比下限低').replace('比上限长', '比上限高')
        t = t.replace('均为触限(分别', '均触限(分别')
        if ':' in t:
            head, tail = t.split(':', 1)
            if tail and REF.search(tail) and (INTERVAL.search(head) or LIST.search(head)):
                self.clause(head, unit)
                self._original = self.raw = raw
                t = tail
        if re.fullmatch('方向(?:为|是)?偏[高低]', t):
            self.group(self.current, '高于上限' if t.endswith('高') else '低于下限')
            return
        if re.fullmatch(
            '(?:上述|这|该|以上)?' + COUNT + r'个?(?:测点|处|点)(?:都|均)?(?:需|须|应)隔离复测', t
        ):
            return
        t = re.sub(
            r'(?<!\d)m(\d{1,3})(?:~|至|到|-|—)m(\d{1,3})',
            lambda m: (
                '、'.join('m' + str(i) for i in range(int(m[1]), int(m[2]) + 1))
                if 1 <= int(m[1]) <= int(m[2]) <= 12
                else 'm0'
            ),
            t,
        )
        if re.fullmatch(r'(?:[上下]限)(?:为|是|:|=)?' + V, t) and not self.current:
            col = int(t.startswith('上'))
            if len({row[col] for row in self.values.values()}) == 1:
                self.group(self.all, t)
                self.current = []
                return
        refs, t = references(t)
        points = [int(x['index'] or x['ordinal']) for x in refs]
        if points and self.listed(t, refs, points, unit):
            return
        t = (
            t.replace('在上限之内', '低于上限')
            .replace('在下限之内', '高于下限')
            .replace('碰上限', '触上限')
            .replace('碰下限', '触下限')
        )
        if (
            points
            and INTERVAL.search(t)
            and len(points) == len(set(points))
            and not re.search(DEC, t[: refs[-1].end()])
        ):
            self.group(points, t[refs[-1].end() :], True)
            return
        if points and re.fullmatch('在?正中(?:间)?', t[refs[-1].end() :]):
            self.group(points, '', True)
            for i in points:
                if i in self.values:
                    self.check(i, '中点', t, ())
            return
        if points and len(points) > 1:
            body = t[refs[-1].end() :]
            listed = re.fullmatch(
                r'((?:为|均为)?(?:限内|触限|越限))\((' + LIST.pattern + r')\)', body
            )
            if listed:
                vals = re.split('[、和与及]', listed[2])
                if len(vals) == len(points):
                    for i, v in zip(points, vals):
                        self.group([i], '实测' + v, True)
                    self.group(points, listed[1], True)
                    return
            sides = re.fullmatch(
                r'(均触限)?\(?分别(?:等于|贴着?|触及?)?([上下]限(?:[、和与][上下]限)+)\)?', body
            )
            if sides and len(sides[2].split('限')) - 1 == len(points):
                for i, side in zip(points, re.findall(SIDE, sides[2])):
                    self.group([i], '触' + side, True)
                self.current = points
                return
        if not points and self.count_states(t):
            return
        if len(points) > 1 and re.fullmatch(
            '分别(?:等于|触及?|贴着?)[上下]限', t[refs[-1].end() :]
        ):
            self.group(points, t[refs[-1].end() :].replace('分别', ''), True)
            return
        if len(points) > 1 and re.fullmatch('为[\u4e00-\u9fa5]{1,4}径', t[refs[-1].end() :]):
            self.group(points, '', True)
            return
        if re.match('二者|两者|这两点|这两处', t) and len(self.history) >= 2:
            ids = self.history[-2:]
            gap = re.search('相差(' + V + ')', t)
            if gap and all(i in self.values for i in ids):
                observed = abs(self.values[ids[0]][2] - self.values[ids[1]][2])
                v = quantity(gap[1], unit)
                self.add('测点间距', t, fmt(observed), observed == v if v is not None else None)
                t = t[gap.end() :]
            if t:
                self.group(ids, t)
            return
        if refs and '分别' in t and len(points) >= 2:
            lhs, tail = t.split('分别', 1)
            if re.search(DEC, lhs) and re.search('压在|等于|触|贴', tail):
                for j, r in enumerate(refs):
                    chunk = lhs[r.end() : refs[j + 1].start() if j + 1 < len(refs) else len(lhs)]
                    if re.search(DEC, chunk):
                        self.group([points[j]], chunk, True)
        if re.fullmatch(
            r'(?:(?:首件|当前|本件|均|都|第|共)*)?(?:无越限和触限点|无触限或越限点)', t
        ):
            self.group(self.all, '全部限内')
            return
        if len(points) == 2 and re.search(r'm\d+(?:即|就是|也称|等同于|指的是|也就是)m\d+', t):
            self.add(
                '测点别名',
                t,
                '同一测点' if points[0] == points[1] else '指向不同原表行',
                points[0] == points[1],
            )
            self.group([points[-1]], t[refs[-1].end() :], True)
            return
        if not points and re.fullmatch(
            COUNT + r'个?(?:测点|点|处)(?:都|均|全)?(?:在)?(?:限内|触限|越限|合格)', t
        ):
            if len(self.cohort) > 1 and str(len(self.cohort)) == idx(re.match(COUNT, t)[0]):
                self.group(self.cohort, t)
            elif str(len(self.all)) == idx(re.match(COUNT, t)[0]):
                self.group(self.all, t)
            else:
                self.hold('数量不足以确定具体测点')
            return
        if not points and re.fullmatch(
            r'(?:本件|首件|共|表里|首件共|首检表共)?'
            + COUNT
            + r'(?:个|处)?(?:测点|行|处|点)(?:中)?[:：]?',
            t,
        ):
            n = idx(re.search(COUNT, t)[0])
            self.add('测点总数', t, str(len(self.all)) + '个测点', n == str(len(self.all)))
            return
        if (
            not points
            and re.search('限带|共用|都用|^上下限|^公差带', t)
            and (INTERVAL.search(t) or BAND.search(t))
        ):
            self.group(self.all, t)
            self.current = []
            return
        if len(points) >= 2 and ('分别' in t or '依次' in t):
            tail = re.split('分别|依次', t)[-1]
            sides = re.fullmatch(
                r'(?:等于|贴着?|压在|触及?|在)?([上下])限?[、和与及](?:触及?|等于|贴着?)?([上下])限(?:触限)?',
                tail,
            )
            paired = re.fullmatch(
                r'(?:等于|触及?)(?:各自)?([上下]限)(' + V + r'(?:[、和与]' + V + r')+)', tail
            )
            if (
                sides
                and len(points) == 2
                or paired
                and len(points) == len(re.findall(V, paired[2]))
            ):
                for j, i in enumerate(points):
                    self.group(
                        [i],
                        '触'
                        + (
                            sides[j + 1] + '限'
                            if sides
                            else paired[1] + re.findall(V, paired[2])[j]
                        ),
                        True,
                    )
                self.current = points
                self.pair = points if len(points) == 2 else []
                return
        if not refs:
            seq = LIST.search(t)
            if seq and not re.search(
                r'[上下]限|限带|之间|位于|区间|范围|最[大小]', t[: seq.start()] + t[seq.end() :]
            ):
                vals = re.split('[、和与及]', seq[0])
                ids = self.current if len(self.current) == len(vals) else self.all
                if len(ids) == len(vals) and re.search(
                    r'实测|首件|依次|分别|测点|读数|量得|量出来|[两二三四五六七八九十\d]个?[处片根点]',
                    t,
                ):
                    declared = re.search(UNIT + '$', vals[-1])
                    for i, v in zip(ids, vals):
                        if declared and not re.search(UNIT, v):
                            v += declared[0]
                        self.group([i], '实测' + v, True)
                    self.mentioned.clear()
                    self.standalone.clear()
                    self.current = ids[:]
                    self.pair = ids[:] if len(ids) == 2 else []
                    tail = t[seq.end() :]
                    if tail:
                        self.group(ids, tail)
                    return
            if REMAINDER.search(t):
                t = re.sub(
                    r'((?:其余|剩余|其他|另))(' + CN + r')(?=[点处项个])',
                    lambda m: m[1] + idx(m[2]),
                    t,
                )
            elif re.match('(?:均|都|二者|两者|这两点|这两处|上述各点)', t) and not GROUP.search(t):
                if (
                    len(self.standalone) > 1
                    and len(self.cohort) <= 1
                    and set(self.standalone) != set(self.all)
                    and len(self.mentioned) == len(self.all)
                ):
                    self.hold('请核实概括作用于最近一组还是整表')
                    return
                if len(self.cohort) > 1:
                    ids = self.cohort[:]
                    self.group(ids, t)
                    return
            if INTERVAL.search(t):
                self.group(self.all if ALL.search(t) else self.current, t)
                return
            if (
                re.fullmatch(
                    '(?:首件|本件|全表|所有测点|全部|均|都|壁厚|整体|均未|没有)*(?:无越限和触限点|限内|合格|越限|触限|未越限)',
                    t,
                )
                and not self.current
            ):
                self.group(self.all, t.replace('无越限和触限点', '全部限内'))
                return
        if not points and t.startswith(('前者', '后者')) and (not self.pair or len(self.pair) != 2):
            self.hold('代词缺少一对明确测点')
            return
        if t.startswith('即') and self.last_quantity is not None and not points:
            self.group(self.current, t)
            return
        super().clause(t, unit)
        if (
            len(self.cohort) == 2
            and len(set(self.cohort)) == 2
            and all(i in self.values for i in self.cohort)
        ):
            self.pair = self.cohort[:]
