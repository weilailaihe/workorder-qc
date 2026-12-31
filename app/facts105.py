"""Small fact grammar for scoped dimensional assertions.

A state belongs to a set of row numbers. A count is the cardinality of its
intersection with a previously resolved population. Comparisons use signed
decimal micrometres; quantifiers never change the measurement itself.
"""

import operator
import re
from facts103 import anchor, idx, fmt, V, COUNT, UNIT, quantity, NUM
from review104 import Measurements as Prior

OPS = {
    '不低于': operator.ge,
    '至少': operator.ge,
    '不少于': operator.ge,
    '不小于': operator.ge,
    '不大于': operator.le,
    '不超过': operator.le,
    '至多': operator.le,
    '最多': operator.le,
    '少于': operator.lt,
    '小于': operator.lt,
    '低于': operator.lt,
    '不足': operator.lt,
    '多于': operator.gt,
    '大于': operator.gt,
    '超过': operator.gt,
    '高于': operator.gt,
    '等于': operator.eq,
    '恰好': operator.eq,
    '正好': operator.eq,
    '恰有': operator.eq,
    '只有': operator.eq,
    '仅有': operator.eq,
    '仅': operator.eq,
    '为': operator.eq,
    '有': operator.eq,
    '是': operator.eq,
    '共': operator.eq,
    None: operator.eq,
}
COMPARE = '(?:' + '|'.join(sorted(filter(None, OPS), key=len, reverse=True)) + ')'
ROW = r'(?:个?(?:测点|点位|点|位置|行|处|孔|项|片|截面|数据))'
LIST = r'm\d+(?:[与及、和]m\d+)*'
SIDE = r'[上下]限'
DIR = r'(?:高于|低于|大于|小于|等于|触及|触|达到|超出|越过|超过|超|越|碰到|压在|顶在|贴着|卡着|压|落在|在)'
EDGE = r'(?:触限|触边|压线|踩线|卡在界限上|等于界限|落在边界上|贴边界|卡在边界上)'
OUT = r'(?:越限|出界|越界|超出上下限|超出界限|超限|超差|超标|超出去|超出公差(?:范围|带)?|在公差带之外|在限外|超出范围|限外)'
INSIDE = r'(?:严格)?(?:位于|落在|处于|在)?(?:严格)?(?:限内|界内|上下限之间|公差带内|公差范围内|区间里头|区间内|界限内|范围内|合格)'
NEG = r'(?:并未|未曾|没有|没|不曾|未见|未|并非|并不|不是|不得|不可|不应|不能|不|无)'
FILL = r'(?:实际|恰好|刚好|正好|刚|恰|刚巧|刚刚|已经|已|也|只|仅|属|属于|是|为|则|算|算作|判为|认作|当作|归为|归入|归到|判作|记作|视作|视为|算是|认为|写成|说成|发生|出现|碰巧|可|可以|对应|各自|的|仍|还|确实|虽|全部|均|都)'
PRED = rf'(?:{DIR}(?:各自|对应)?{SIDE}(?:上)?|{EDGE}|{OUT}|{INSIDE}|偏大|偏小|上越限|下越限|[上下]限(?:相等|齐平|持平|一致))'
STATE = re.compile(rf'{FILL}{{0,5}}({NEG})?{FILL}{{0,5}}(?:与|和)?({PRED})')
SIZE = rf'({COUNT}){ROW}'
FIRST = re.compile(rf'({COMPARE})?有?({COUNT})(?:{ROW}|个)(.+)')
LAST = re.compile(
    rf'(.+?)(?:的)?(?:测点|点位|点|行|处|项)?(?:数目|数量|总数)?(?:共有|合计|总计|共计|一共|共)?({COMPARE})?有?({COUNT})(?:{ROW}|个)'
)
TOTAL = re.compile(
    rf'(?:本表|本次|首检表|首检|首件|本件|测量表|表内|全表|共计|总计|合计|一共|总共|共有|有|共){{0,4}}(?:测量了?|测了?|量了?|检查了?|检测了?|记录了?)?{SIZE}(?:之?中|里面|里)?'
)
SCOPED = re.compile(rf'({LIST})(?:这|共|合计|一共)?(?:{SIZE})?(?:当中|之中|中|里面|里)(.+)')
REFSET = re.compile(rf'({LIST}|(?:前|后){SIZE})(.+)')
REPEAT = re.compile(
    rf'(?:这|以上|上述|全表|首件|本件|本表|所有|全部)?{SIZE}(?:中)?((?:都|均|全|皆|没有|无).+)'
)
PREAMBLE = re.compile(
    rf'(?:首检|首件|本次)?[\u4e00-\u9fff]{{1,16}}?(?:检验|检查|测量|检测|测|量|车)(?:了|共)?{SIZE}'
)
LABEL = re.compile(
    r'(?:首件|首检件|工件|本件|样件|产品)(?:为|是|名称为|名称:)([\u4e00-\u9fff]{1,20})'
)
INTRO = re.compile(
    r'(?:测点|实测|合格|通过|符合|放行|全批|整批|复测|批准|确认|已|超|越|限|差|值|不良|异常|正常|尺寸|偏|问题|检出|责任|原因|缺陷|返工|投诉|完成|风险|不|待|无|报废|隔离|签|出货|同意|应|安全|可用|退货|交付|达标|OK|失效)'
)
DIST = r'(?:距|距离|离|与|到)'
RANK = r'(?:最高|最低|最大|最小)'
AMOUNT = r'(?:超出量|越界量|越限量|超差量|超限量|超标量|越限幅度|超差幅度|超出的量)'
ORD = r'(?:实测值?|测量值|数值|读数|实测尺寸)'
VALUE_LIST = rf'{V}(?:[、与和及]{V})+'


def normalize(text):
    t = anchor(text)
    t = re.sub(
        r'^(若|如果|假设|假如|要是)(m\d+)(?=(?:再)?(?:增加|减少|加上|减去|增大|减小))', r'\2\1', t
    )
    t = re.sub(r'允许的?(?:最大|最高)(?:读数|尺寸|限值|值)', '上限', t)
    t = re.sub(r'允许的?(?:最小|最低)(?:读数|尺寸|限值|值)', '下限', t)
    t = re.sub(r'(?:测点|点位|行号)(\d+)(?=等于|越|在|实测|高|低|恰|正|比|与|和|及|$)', r'm\1', t)
    t = re.sub(
        r'(?:测点|点位)(\d+(?:[、和与及]\d+)+)(?![.\d])',
        lambda m: '、'.join('m' + v for v in re.split('[、和与及]', m[1])),
        t,
    )
    t = re.sub(r'(?<=\d)=(?=一个|一高一低|一低一高)', '', t)
    t = (
        t.replace('各自的上限', '上限')
        .replace('各自的下限', '下限')
        .replace('各自上限', '上限')
        .replace('各自下限', '下限')
    )
    return t


def test_state(pred, row):
    lo, hi, x = row
    if pred in ('偏小', '下越限'):
        return x < lo
    if pred in ('偏大', '上越限'):
        return x > hi
    if re.fullmatch(OUT, pred):
        return x < lo or x > hi
    if re.fullmatch(EDGE, pred):
        return x == lo or x == hi
    if re.fullmatch(INSIDE, pred):
        return lo < x < hi
    bound = hi if '上限' in pred else lo
    if pred.startswith(('大于', '高于')):
        return x > bound
    if pred.startswith(('低于', '小于')):
        return x < bound
    if pred.startswith(('超', '越')):
        return x > hi if '上限' in pred else x < lo
    return x == bound


def state_label(lo, hi, x):
    return (
        '低于下限' + fmt(lo - x)
        if x < lo
        else (
            '高于上限' + fmt(x - hi)
            if x > hi
            else '触下限' if x == lo else '触上限' if x == hi else '严格限内'
        )
    )


def integer(s):
    return int(idx(s))


def outside_distance(lo, hi, x):
    return max(lo - x, x - hi, 0)


class Measurements(Prior):
    def reset(self):
        super().reset()
        self.counted = set()
        self.pending_side = None
        self.conditional = None
        self.last_sequence = []

    def bind(self, ids):
        if not ids or len(set(ids)) != len(ids):
            self.hold('组内点号相同或范围不明')
            return False
        return self.source(ids, self.raw)

    def check_state(self, ids, predicate):
        match = STATE.fullmatch(predicate)
        if not match:
            return False
        if not ids:
            self.hold('状态陈述缺少确定的测点范围')
            return True
        if not all(i in self.values for i in ids):
            self.bind(ids)
            return True
        neg, pred = match.groups()
        self.active = list(ids)
        for i in ids:
            ok = test_state(pred, self.values[i]) != bool(neg)
            self.add('区间', predicate, state_label(*self.values[i]), ok, i)
        return True

    def total(self, size):
        self.active = self.all
        self.add('测点总数', size, str(len(self.all)), integer(size) == len(self.all))

    def cardinal(self, t, ids=None):
        t = re.sub(
            r'^(?:全表|首件|首检|本表|表内|本次|本件|合计|共计|其中|总计|总共|一共|共有|正好有){1,4}',
            '',
            t,
        )
        a = FIRST.fullmatch(t)
        b = LAST.fullmatch(t)
        z = re.fullmatch(r'(.+?)(?:的)?(?:测点|点)?(?:一个|一处|一点)(?:都|也)?(?:没有|无)', t)
        if a and STATE.fullmatch(a[3]):
            op, count, body = a.groups()
        elif b and STATE.fullmatch(b[1]):
            body, op, count = b.groups()
        elif z and STATE.fullmatch(z[1]):
            body, op, count = z[1], None, '0'
        else:
            return False
        if re.match('均|全|都', body) and ids is None:
            return False
        neg, pred = STATE.fullmatch(body).groups()
        group = self.all if ids is None else ids
        actual = {i for i in group if test_state(pred, self.values[i]) != bool(neg)}
        self.active = list(group)
        self.add(
            '范围计数',
            t,
            f'{len(actual)}处，' + ('、'.join(f'M{i:02}' for i in sorted(actual)) or '无符合项'),
            OPS[op](len(actual), integer(count)),
            matchingPoints=sorted(actual),
        )
        if ids is None:
            self.counted.update(actual)
        return True

    def quantified(self, t):
        # Negation outside a universal quantifier is different from pointwise negation.
        m = re.fullmatch(
            rf'(?:并非|并不是|不是|并不)(?:全表|全部|所有|每一|每个|各)(?:的)?(?:{ROW})?(?:都|均|全都)?(.+)',
            t,
        )
        if not m:
            m = re.fullmatch(
                rf'(?:全表|全部|所有|各)(?:的)?(?:{ROW})?(?:并非|不是|并不|并不是)(?:全都|都|均)(.+)',
                t,
            )
        none = re.fullmatch(
            rf'({LIST}|全表|全部|所有|各)?(?:测点|点)?(?:中|里)?(?:没有|无|没)(?:任何)?(?:一个|一处|一点|一项|一行)(?:点|测点|点位)?(.+)',
            t,
        )
        if not (m or none):
            return False
        state = STATE.fullmatch(m[1] if m else none[2])
        if not state:
            return False
        ids = self.selected(none[1]) if none and none[1] and none[1].startswith('m') else self.all
        if not self.bind(ids):
            return True
        self.active = ids
        hits = [i for i in ids if test_state(state[2], self.values[i]) != bool(state[1])]
        ok = len(hits) < len(ids) if m else not hits
        self.add(
            '量词否定', t, f'范围内{len(ids)}处，符合所述条件{len(hits)}处', ok, matchingPoints=hits
        )
        return True

    def pairwise(self, t):
        one = re.fullmatch(
            rf'(?:({LIST}))?(?:其中)?(?:一个|一处|一点)(偏大|偏小|压[上下]限|触[上下]限|高于上限|低于下限)',
            t,
        )
        if self.pending_side:
            pair, first, original = self.pending_side
            self.pending_side = None
            if one and not one[1]:
                if not all(i in self.values for i in pair):
                    return True
                self.active = pair
                ok = any(
                    test_state(first, self.values[u]) and test_state(one[2], self.values[v])
                    for u, v in (pair, pair[::-1])
                )
                self.add(
                    '两点无序组合',
                    original + '，' + t,
                    '、'.join(state_label(*self.values[i]) for i in pair),
                    ok,
                )
                self.current = self.pair = pair
                return True
            self.hold('并列陈述不完整')
        if one:
            ids = self.selected(one[1]) if one[1] else self.current
            if len(ids) == 2:
                if self.bind(ids):
                    self.pending_side = (ids[:], one[2], self.raw)
                return True
        return False

    def scopes(self, t):
        scope = SCOPED.fullmatch(t)
        if scope and self.card_test(scope[3]):
            ids = self.selected(scope[1])
            if self.bind(ids):
                if scope[2]:
                    self.add('组内测点数', scope[2], str(len(ids)), integer(scope[2]) == len(ids))
                self.cardinal(scope[3], ids)
            return True
        both = re.fullmatch(
            rf'((?:全表|本表|表内|首件|本件|共计|合计|总共|共)?{COUNT}{ROW})(?:当中|中|之中)(.+)', t
        )
        if both and TOTAL.fullmatch(both[1]) and self.card_test(both[2]):
            self.total(TOTAL.fullmatch(both[1])[1])
            self.cardinal(both[2])
            return True
        dirs = re.fullmatch(
            rf'(?:其中)?({DIR}{SIDE})[、与和及]({DIR}{SIDE})(?:的)?(?:各|分别)(?:有|为)?({COUNT})(?:个|{ROW})',
            t,
        )
        if dirs:
            for pred in dirs[1], dirs[2]:
                self.cardinal(pred + '的有' + dirs[3] + '处')
            return True
        rest = re.fullmatch(rf'(?:其余|剩余|其他)(?:的)?(?:{SIZE})?(.+)', t)
        if rest and self.counted and not self.mentioned and STATE.fullmatch(rest[2]):
            ids = [i for i in self.all if i not in self.counted]
            self.active = ids
            if rest[1]:
                self.add('剩余数量', rest[1], str(len(ids)), integer(rest[1]) == len(ids))
            if ids:
                self.check_state(ids, rest[2])
            return True
        uniform = REPEAT.fullmatch(t)
        if uniform and STATE.fullmatch(uniform[2]):
            ids = self.all
            if not re.match('首件|本件|全表|本表|全部|所有', t) and integer(uniform[1]) != len(ids):
                ids = next(
                    (
                        s[:]
                        for s in (self.cohort, self.current, self.pair)
                        if len(s) == integer(uniform[1])
                    ),
                    None,
                )
                if not ids:
                    return False
            self.active = ids
            self.add('组内测点数', uniform[1], str(len(ids)), len(ids) == integer(uniform[1]))
            return self.check_state(ids, uniform[2])
        return self.cardinal(t)

    def card_test(self, t):
        # Recognize the complete assertion before committing a new subject.
        a, b = FIRST.fullmatch(t), LAST.fullmatch(t)
        return (a and STATE.fullmatch(a[3])) or (b and STATE.fullmatch(b[1]))

    def rank(self, t, unit):
        m = re.fullmatch(
            rf'(?:全表|所有测点中|本件|各点中)?(?:{ORD})?({RANK})(?:的)?(?:{ORD}|值|测点|点)?(?:为|是|出现在|来自|:)?(m\d+|{V})',
            t,
        )
        if not m:
            r = re.fullmatch(rf'(m\d+)(?:的)?(?:{ORD})?({RANK})', t)
            if r:
                op, who = r[2], r[1]
        if m or r:
            if m:
                op, who = m.groups()
            vals = {i: row[2] for i, row in self.values.items()}
            peak = (max if op in ('最大', '最高') else min)(vals.values())
            ids = [i for i, v in vals.items() if v == peak]
            self.active = self.all
            if who.startswith('m'):
                i = int(who[1:])
                if not self.bind([i]):
                    return True
                ok = i in ids
            else:
                val = quantity(who, unit)
                ok = None if val is None else val == peak
            self.add(
                '读数极值',
                t,
                fmt(peak) + '，' + '、'.join('M%02d' % i for i in ids),
                ok,
                matchingPoints=ids,
            )
            return True
        spread = re.fullmatch(
            rf'(?:全表|本次|首件|测点)?(?:{ORD})?(极差|最大(?:{ORD}|值)?[与和减到]最小(?:{ORD}|值)?(?:之差|相差|差值)?|最大{AMOUNT})(?:为|是|:|等于|达)?({V})',
            t,
        )
        if spread:
            vals = [v[2] for v in self.values.values()]
            ref = (
                max(outside_distance(*v) for v in self.values.values())
                if re.search(AMOUNT, spread[1])
                else max(vals) - min(vals)
            )
            val = quantity(spread[2], unit)
            self.active = self.all
            self.add('全表极值', t, fmt(ref), None if val is None else val == ref)
            return True
        return False

    def metric(self, ids, body, unit):
        # A single row's distance to either limit, with an optional comparison.
        dist = re.fullmatch(
            rf'(?:的)?(?:{ORD})?{DIST}({SIDE})(?:的)?(?:距离|间距|差值)?(?:比|较)(?:m(\d+)(?:的)?(?:{ORD})?)?(?:{DIST})?({SIDE})?(?:的)?(?:距离|间距|差值)?(?:还|要|更)?(近|远|大|小|长|短|多|少)(?:了)?({V})?',
            body,
        )
        far = re.fullmatch(
            rf'(?:的)?(?:{ORD})?(?:{DIST}({SIDE})最(近|远)|最(靠近|接近|远离)({SIDE}))', body
        )
        extent = re.fullmatch(
            rf'(?:的)?({AMOUNT}|(?:距|距离|离){SIDE}(?:的)?(?:距离|差值)?|实测值|读数|实际值)({COMPARE})({V})',
            body,
        )
        if (
            extent
            and extent[1] in ('读数', '实测值', '实际值')
            and extent[2] in ('为', '是', '等于', '有')
        ):
            return False
        if not (dist or far or extent):
            return False
        if not ids or any(i not in self.values for i in ids):
            self.hold('缺少唯一的比较对象')
            return True

        def gap(i, side):
            a, b, x = self.values[i]
            return abs(x - (b if side == '上限' else a))

        self.active = ids
        for i in ids:
            if dist:
                j = int(dist[2]) if dist[2] else i
                if j not in self.values or not (dist[2] or dist[3]):
                    self.hold('比较对象或界限不明')
                    continue
                s, t = dist[1], dist[3] or dist[1]
                a, b = gap(i, s), gap(j, t)
                expected = quantity(dist[5], unit) if dist[5] else None
                ok = a < b if dist[4] in '近小短少' else a > b
                if dist[5]:
                    ok = ok and abs(a - b) == expected if expected is not None else None
                self.add(
                    '距离排序',
                    body,
                    f'M{i:02}距{s}{fmt(a)}，M{j:02}距{t}{fmt(b)}',
                    ok,
                    i,
                    referencePoint=j,
                )
            elif far:
                s = far[1] or far[4]
                actual = gap(i, s)
                peak = (max if (far[2] or far[3]) in ('远', '远离') else min)(
                    gap(j, s) for j in self.all
                )
                self.add(
                    '距离极值', body, f'距{s}{fmt(actual)}，全表极值{fmt(peak)}', actual == peak, i
                )
            else:
                field, op, value = extent.groups()
                if re.fullmatch(AMOUNT, field):
                    actual = outside_distance(*self.values[i])
                elif re.search(SIDE, field):
                    actual = gap(i, re.search(SIDE, field)[0])
                else:
                    actual = self.values[i][2]
                claimed = quantity(value, unit)
                self.add(
                    '数值比较',
                    body,
                    fmt(actual),
                    None if claimed is None else OPS[op](actual, claimed),
                    i,
                )
        return True

    def sequence(self, t, unit):
        seq = re.fullmatch(
            rf'({LIST}|(?:前|后){COUNT}{ROW})(?:各自)?(?:的)?(?:{ORD})?(分别|依次|各自)?(?:为|是|对应|的)?({VALUE_LIST})',
            t,
        )
        if seq and (seq[2] or '各自' in t or re.search(ORD, t)):
            ids = self.selected(seq[1])
            vals = re.split('[、和与及]', seq[3])
            if len(ids) != len(vals) or len(set(ids)) != len(vals):
                self.hold('点位与读数不能逐一对应')
                return True
            if self.bind(ids):
                suffix = re.search(UNIT + '$', vals[-1])
                for i, v in zip(ids, vals):
                    if suffix and not re.search(UNIT, v):
                        v += suffix[0]
                    self.group([i], '实测' + v, True)
                self.current = ids
                self.last_sequence = ids[:]
                self.pair = ids if len(ids) == 2 else []
            return True
        pair = re.fullmatch(
            rf'({LIST}|(?:前|后){COUNT}{ROW})(?:各自)?(?:的)?(?:状态|结果|判定)?(?:分别|依次)(?:为|是|属|判为)?(.+)',
            t,
        )
        if not pair:
            return False
        fragments = re.split('[、和与及]', pair[2].replace('触及', '触'))
        if len(fragments) < 2:
            return False
        # “高于上限和低于下限各 N” carries a single shared magnitude.
        share = re.fullmatch(rf'({DIR})({SIDE})[、和与及](?:({DIR}))?({SIDE})各({V})', pair[2])
        if share:
            fragments = [
                share[1] + share[2] + share[5],
                (share[3] or share[1]) + share[4] + share[5],
            ]
        if not all(
            STATE.fullmatch(v) or re.fullmatch(rf'(?:恰好|刚好|正好|恰)?{DIR}{SIDE}{V}', v)
            for v in fragments
        ):
            return False
        ids = self.selected(pair[1])
        if len(ids) != len(fragments):
            self.hold('点号与状态数量不等')
        elif self.bind(ids):
            for i, v in zip(ids, fragments):
                if not self.check_state([i], v):
                    self.group([i], v, True)
            self.current = ids
            self.pair = ids if len(ids) == 2 else []
        return True

    def ranges(self, t, unit):
        # A part feature can introduce a range, but is never itself a measurement.
        block = re.fullmatch(
            r'([\u4e00-\u9fff]{1,18}?)(?:测点|点位)(\d{1,2})(?:至|到|~|-)(?:测点|点位)?(\d{1,2})', t
        )
        if block and not INTRO.search(block[1]):
            start, end = int(block[2]), int(block[3])
            if start > end:
                self.hold('点号范围逆序')
            elif self.bind(list(range(start, end + 1))):
                self.add('点号范围', block[0], f'原表第{start}至{end}行', True)
            return True
        band = re.fullmatch(
            rf'({LIST}|全表|本表|本件|各点|各测点)?(?:的)?(?:规范|规格|图纸|公差带|允许范围|限值|公差范围|上下限)(?:要求|范围)?(?:为|是|:|均为|均是)?({V})(?:至|到|~|-|—)({V})',
            t,
        )
        inside = re.fullmatch(
            rf'({LIST})?(?:均|都|全部)?(?:严格)?(?:处于|位于|介于|在|落在)({V})(?:至|到|~|-|—|和|与)({V})(?:之间|之内)',
            t,
        )
        match = band or inside
        if not match:
            return False
        who, lo, hi = match.groups()
        if who and who[0] == 'm':
            ids = self.selected(who)
        elif who:
            ids = self.all
        elif band:
            if len(set((a, b) for a, b, x in self.values.values())) > 1:
                self.hold('各测点限值不同，需写明适用的点号')
                return True
            ids = self.all
        else:
            ids = self.current[:]
        if not ids or (who and who.startswith('m') and not self.bind(ids)):
            self.hold('区间缺少明确测点')
            return True
        suffix = re.search(UNIT + '$', hi)
        if suffix and not re.search(UNIT, lo):
            lo += suffix[0]
        a, b = quantity(lo, unit), quantity(hi, unit)
        if None in (a, b) or a >= b:
            self.hold('区间单位不明确或端点顺序异常')
            return True
        self.active = ids
        for i in ids:
            if i not in self.values:
                self.hold('需核对点号')
                continue
            l, h, x = self.values[i]
            if band:
                self.add('公差带端点', t, fmt(l) + '至' + fmt(h), (a, b) == (l, h), i)
            else:
                self.add('首检区间端点', t, fmt(l) + '至' + fmt(h), (a, b) == (l, h), i)
                self.add('读数区间', t, fmt(x), a < x < b, i)
        return True

    def table_values(self, t, unit):
        # An ordered row vector is only bound when both the scope and length agree.
        m = re.fullmatch(
            rf'(?:全表|首件|本件)?(?:{SIZE})?(?:各点|各行)?(?:{ORD})?(?:按顺序|分别|依次)?(?:为|是|:)?({VALUE_LIST})(?:\((?:即|折合|换算为|相当于)({VALUE_LIST})\))?',
            t,
        )
        if not m or not re.search(ORD + '|依次|分别|按顺序', t):
            return False
        if (
            not m[1]
            and not re.search('全表|各点|各行', t)
            and self.current
            and len(self.current) < len(self.all)
        ):
            return False
        if len(re.split('[、和与及]', m[2])) != len(self.all):
            self.hold('读数个数与整表不一致')
            return True
        if m[1]:
            self.total(m[1])
        who = '、'.join('m' + str(i) for i in self.all)
        for vals in m[2], m[3]:
            if vals:
                self.sequence(who + '分别为' + vals, unit)
        return True

    def movement(self, ids, body, unit):
        after = re.fullmatch(
            rf'(?:的)?(?:实测值?|读数)?(?:还得|还需|再|需|还要)?(加上|增加|增大|减少|减去|减小|加|减)({V})(?:就|才|才能|方能|恰好|刚好|正好|会|后|刚){{0,4}}(?:到|碰到|达到|等于|抵达|触及|为)({SIDE})',
            body,
        )
        hypothetical = re.fullmatch(
            rf'(?:的)?(?:读数|实测值?)?(?:若|如果|假如|假设|要是)(?:再)?(增加|减少|加上|减去|增大|减小)({V})(?:后)?',
            body,
        )
        if not (after or hypothetical):
            return False
        if len(ids) != 1 or ids[0] not in self.values:
            self.hold('改变量缺少唯一对应的测点')
            return True
        i = ids[0]
        m = after or hypothetical
        v = quantity(m[2], unit)
        if v is None:
            self.hold('改变量缺少长度单位')
            return True
        a, b, x = self.values[i]
        y = x + v if m[1][0] in '加增' else x - v
        self.active = [i]
        if after:
            side = after[3]
            self.add(
                '变动后读数',
                body,
                fmt(y) + '，' + side + fmt(b if side == '上限' else a),
                y == (b if side == '上限' else a),
                i,
            )
        else:
            self.conditional = (i, (a, b, y), self.raw)
        return True

    def clause(self, raw, unit='mm'):
        self._original = self.raw = raw
        self.unit = unit
        self.active = []
        t = normalize(raw)
        previous, self.last_sequence = self.last_sequence, []
        converted = re.fullmatch(
            rf'(?:即|也就是|分别折合|换算为|折合|对应为|相当于)({VALUE_LIST})', t
        )
        if previous and converted:
            t = '、'.join('m' + str(i) for i in previous) + '分别为' + converted[1]
        directional = re.fullmatch(
            rf'({LIST})?(?:的)?(?:{ORD})?(?:都|均|各)?(超出|超过|越过|高出|高于|低于|低出|低过|高过|超|跌破)了?({SIDE})(?:约为|有|达|了)?({V})',
            t,
        )
        if directional and '约' not in t and not self.conditional:
            points, verb, side, value = directional.groups()
            ids = self.selected(points) if points else self.current[:]
            if ids:
                goes_down = verb.startswith(('低', '跌')) or (
                    side == '下限' and verb in ('超出', '超', '越过')
                )
                self.group(ids, ('低于' if goes_down else '高于') + side + value, bool(points))
                return
        direct = re.fullmatch(rf'({LIST})的?{ORD}(?:折合为?|折算为|换算为|相当于|等于|合)({V})', t)
        if direct and not self.conditional:
            self.group(self.selected(direct[1]), '实测' + direct[2], True)
            return
        if self.conditional:
            i, row, old = self.conditional
            self.conditional = None
            state = STATE.fullmatch(re.sub('^(?:那么|则|便|就|将|会|应该|应当){1,3}', '', t))
            if state:
                self.active = [i]
                self.add(
                    '假设变化',
                    old + '，' + raw,
                    fmt(row[2]) + '，' + state_label(*row),
                    test_state(state[2], row) != bool(state[1]),
                    i,
                )
                return
            self.hold('假设变化后的结论需复核')
        if ':' in t and re.search('[:：]', raw):
            left, right = re.split('[:：]', raw, maxsplit=1)
            if right and (
                self.heading(normalize(left))
                or self.card_test(normalize(left))
                or re.fullmatch(rf'{SIZE}(?:当中|之中|中).+', normalize(left))
                or re.fullmatch(rf'{LIST}分别.+', normalize(left))
            ):
                self.clause(left, unit)
                self.clause(right, unit)
                return
        head = self.heading(t)
        if head:
            if head != 'label':
                self.total(head)
            return
        gapdiff = re.fullmatch(rf'm(\d+)比m(\d+)(多|少)(?:超差|越限|超出|超标|超限)(?:了)?({V})', t)
        if gapdiff:
            ids = list(map(int, gapdiff.group(1, 2)))
            if self.bind(ids):
                a, b = [outside_distance(*self.values[i]) for i in ids]
                amount = quantity(gapdiff[4], unit)
                diff = a - b if gapdiff[3] == '多' else b - a
                self.active = ids
                self.add(
                    '越限量比较',
                    t,
                    fmt(a) + '与' + fmt(b),
                    None if amount is None else diff > 0 and diff == amount,
                )
            return
        inline = re.fullmatch(
            rf'((?:m\d+)?(?:的)?(?:读数|实测值?)?(?:若|如果|要是|假如|假设)(?:再)?(?:增加|减少|加上|减去|增大|减小){V}(?:后)?)(?:就会|则会|便会|将会|会|将|就|则|便)(.+)',
            t,
        )
        if inline and STATE.fullmatch(inline[2]):
            self.clause(inline[1], unit)
            if self.conditional:
                self.clause(inline[2], unit)
            return
        if self.pairwise(t) or self.quantified(t):
            return
        if self.ranges(t, unit) or self.table_values(t, unit):
            return
        if (
            self.rank(t, unit)
            or self.sequence(t, unit)
            or (not self.pending_side and self.scopes(t))
        ):
            return
        m = REFSET.fullmatch(t)
        ids = self.selected(m[1]) if m else self.current[:]
        body = m[3] if m else t
        if m and body.startswith('='):
            body = body[1:]
        if not m and re.match('前者|后者', t) and len(self.pair) == 2:
            ids = [self.pair[int(t.startswith('后者'))]]
            body = body[2:]
        if not m and re.match('该点|此点|它', body):
            body = re.sub('^(?:该点|此点|它)', '', body)
        if self.metric(ids, body, unit) or self.movement(ids, body, unit):
            if m and ids and not self.conditional:
                self.group(ids, '', True)
            return
        if (
            re.fullmatch(r'(?:均|都)?(?:一个|一处|一点)偏[大小](?:一个|一处|一点)偏[大小]', body)
            and len(ids) == 2
            and all(i in self.values for i in ids)
        ):
            a, b = re.findall('偏[大小]', body)
            good = any(
                test_state(a, self.values[u]) and test_state(b, self.values[v])
                for u, v in (ids, ids[::-1])
            )
            self.active = ids
            self.add(
                '越限方向组合', body, '、'.join(state_label(*self.values[i]) for i in ids), good
            )
            return
        if (
            ids
            and STATE.fullmatch(body)
            and re.search(
                '没有|不能归|偏大|偏小|触边|界限|卡着|压[上下]限|超出上下限|落在|超过|界内|之外|超出去|顶在|实际|不得|未曾|不曾|不应|碰到|区间里头',
                body,
            )
        ):
            if m and not self.bind(ids):
                return
            self.check_state(ids, body)
            return
        if not m and ids and re.fullmatch('没毛病|在中间', t):
            if t == '没毛病':
                self.check_state(ids, '限内')
            else:
                self.group(ids, '限内')
            return
        shared = re.fullmatch(
            rf'(?:换算成|折成|折合成|合|换算为)({UNIT})(?:是|为|等于|:)?({NUM})', t
        )
        if shared and len(ids) == 1:
            self.group(ids, '即' + shared[2] + shared[1])
            return
        super().clause(raw, unit)

    def contextual(self, t, unit):
        t = normalize(self.raw)
        t = re.sub(
            r'在([上下]限)(?:以|之)(上|下)(' + V + r')',
            lambda m: ('高于' if m[2] == '上' else '低于') + m[1] + m[3],
            t,
        )
        t = re.sub(
            r'(?:向|往)(上|下)(?:还有|还可|尚有|还剩)(' + V + r')(?:的)?(?:余地|余量|空间)',
            lambda m: '距' + m[1] + '限' + m[2],
            t,
        )
        t = re.sub(r'往([上下])超(?:出|了)?(?=\d)', r'超出\1限', t)
        t = re.sub('(不能|不得|不可|不应)(归入|归到|当成|列为|说是)', '不能判为', t)
        t = t.replace('各自的实测值为', '分别为').replace('它比', '比')
        return super().contextual(t, unit)

    @staticmethod
    def heading(t):
        header = LABEL.fullmatch(t)
        if header and not INTRO.search(header[1]):
            return 'label'
        total = TOTAL.fullmatch(t)
        if total:
            return total[1]
        title = PREAMBLE.fullmatch(t)
        if title and not INTRO.search(t[: title.start(1)]):
            return title[1]
        return None
