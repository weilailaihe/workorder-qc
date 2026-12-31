"""Bind unnumbered readings and distinguish coordinates, limits and deltas."""

import re
from summary106 import alias
from facts105 import (
    Measurements as Previous,
    normalize,
    quantity,
    fmt,
    integer,
    STATE,
    V,
    UNIT,
    COUNT,
    ROW,
    LIST,
)

DECIMAL = rf'\d+\.\d+(?:{UNIT})?'
SET = rf'(?:{LIST}|[前后]{COUNT}{ROW})'
FEATURE = r'(?:外径|孔径|内径|直径|长度|厚度|宽度|孔深|深度|平面度|高度|轴径|孔位|间距|台阶|半径|间隙|止口|尺寸|测量值|实测值?|读数|测得|为|是|为)'
BARE = re.compile(
    rf'(?:(?:首件|首检|原表|本件)(?:共?({COUNT}){ROW})?:?)?(?:{FEATURE}){{0,3}}({DECIMAL}(?:[、和与]{DECIMAL})*)(.+)'
)
REST = re.compile(
    rf'(?:其余|余下|剩下)(?:的)?(?:({COUNT}){ROW})?({DECIMAL}(?:[、和与]{DECIMAL})+)(.+)'
)
SIDE = r'[上下]限'
DELTA = rf'(?:仅|只|还|相|尚|实际|相互)?(?:差值|差距|相差|差|差额|余量|偏差|超出量|越限量)(?:为|是|有|了|达)?({V})(?:(?:即|合|折合)({V}))?'
DIRECTION = r'高于|大于|低于|小于|超过|超出|超|越过|跌破|低|高|大|小|等于|等'
LIMIT = re.compile(
    rf'(?:比)?({DIRECTION})?({SIDE})({V})(?:({DIRECTION}|有|了|达)({V}))?(?:(?:合|即|折合)({V}))?'
)

ACTION_STATE = r'(?:限内|触限|越限|超差|超限|严格限内|触上限|触下限)'


def normalize_state(t):
    t = re.sub(r'^(?:判|判作|判定为|视作|属|为|是)?(?:恰好|恰|正好)?等([上下]限)', r'等于\1', t)
    t = re.sub('^非', '并非', t)
    return t


def sign(verb, side):
    if verb in ('等', '等于'):
        return 0
    if verb in ('低于', '小于', '低', '小', '跌破'):
        return -1
    if verb in ('超', '超出', '越过') and side == '下限':
        return -1
    return 1


class Measurements(Previous):
    def reset(self):
        super().reset()
        self.unbound = False
        self.implicit = []
        self.edge = None
        self.next_gap = False

    def note(self, raw, unit):
        self.raw = self._original = raw
        self.unit = unit
        self.active = []

    def propositions(self, ids, text):
        whole = normalize_state(text)
        if STATE.fullmatch(whole):
            return self.check_state(ids, whole)
        split = re.fullmatch(
            rf'(.+?)(?:但|且|的|也)?((?:不算|未|非|不|并非)?{ACTION_STATE})', whole
        )
        if split and all(STATE.fullmatch(normalize_state(v)) for v in split.groups()):
            for v in split.groups():
                self.check_state(ids, normalize_state(v))
            return True
        return False

    def add_gap(self, i, side, amount, converted=None):
        lo, hi, x = self.values[i]
        gap = abs(x - (hi if side == '上限' else lo))
        self.active = [i]
        for v in (amount, converted):
            if not v:
                continue
            q = quantity(v, self.unit)
            self.add(
                '距' + side + '差值',
                v,
                fmt(gap),
                q == gap if q is not None else None,
                i,
                actualUm=int(gap),
            )

    def boundary(self, i, t, explicit_next=False):
        """A stated endpoint and a residual are different quantities."""
        match = LIMIT.fullmatch(t)
        if not match:
            return False
        verb, side, v, rel, amount, converted = match.groups()
        lo, hi, x = self.values[i]
        bound = hi if side == '上限' else lo
        val = quantity(v, self.unit)
        if not verb and rel not in ('高', '低', '大', '小', '低于', '高于'):
            return False
        if not amount and not explicit_next and verb not in ('等于', '等') and val != bound:
            return False
        self.active = [i]
        self.add(side + '端点', v, fmt(bound), None if val is None else val == bound, i)
        for direction in (verb, rel):
            if direction and direction not in ('有', '达', '了'):
                self.add(
                    '相对位置',
                    direction + side,
                    fmt(x) + ' 对 ' + fmt(bound),
                    sign(direction, side) == int(x > bound) - int(x < bound),
                    i,
                )
        if amount:
            self.add_gap(i, side, amount, converted)
        elif converted:
            q = quantity(converted, self.unit)
            self.add('端点换算', converted, fmt(bound), None if q is None else q == bound, i)
        self.edge = (i, side)
        return True

    def reading(self, t):
        rest = REST.fullmatch(t)
        m = rest or BARE.fullmatch(t)
        if not m:
            return False
        size, sequence, body = m.groups()
        # Do not accept a decimal prefix of a longer number as a value.
        if body[0] in '.0123456789' or not re.match(
            r'(?:均|都|与|比|在|严格|属|位于|高|低|等|超|限|触|越|判|恰|并|正|为|落在|未|不|是|刚|压|小于|大于)',
            body,
        ):
            return False
        vals = re.split('[、和与]', sequence)
        unit = re.search(UNIT + '$', vals[-1])
        if unit:
            vals = [v if re.search(UNIT, v) else v + unit[0] for v in vals]
        if size and not rest:
            self.total(size)
        if rest and not self.mentioned:
            self.hold('其余点缺少已说明的集合')
            return True
        pool = [i for i in self.all if not rest or i not in self.mentioned]
        if rest and size:
            self.add('其余点数', size, str(len(pool)), integer(size) == len(pool))
        ids = []
        for v in vals:
            q = quantity(v, self.unit)
            found = [i for i in pool if self.values[i][2] == q]
            if not found:
                self.add('原表读数', v, '指定范围无此读数', False)
                self.implicit = self.current = []
                self.unbound = True
                return True
            if len(found) > 1:
                # Only an explicit limit may resolve the tie. Never choose by the desired verdict.
                b = LIMIT.fullmatch(body)
                if b and b[5]:
                    found = [
                        i
                        for i in found
                        if self.values[i][int(b[2] == '上限')] == quantity(b[3], self.unit)
                    ]
            if len(found) != 1 or found[0] in ids:
                self.current = self.implicit = []
                self.unbound = True
                self.hold('读数重复，需补充点号或明确的上下限')
                return True
            ids.extend(found)
        self.unbound = False
        self.implicit = ids[:]
        self.bind(ids)
        for i, v in zip(ids, vals):
            self.active = [i]
            self.add('实测', v, fmt(self.values[i][2]), True, i)
        if self.propositions(ids, body):
            return True
        if len(ids) == 1 and self.boundary(ids[0], body, self.next_gap):
            return True
        if re.fullmatch(rf'(?:在|处于|位于){V}(?:到|至|~|与|和){V}之间', body):
            self.ranges(body, self.unit)
        else:
            self.group(ids, body)
        return True

    def clause(self, raw, unit='mm'):
        self.note(raw, unit)
        t = normalize(raw)
        if self.conditional or self.pending_side:
            return super().clause(raw, unit)
        old, self.edge = self.edge, None
        if self.section == 2 and not self.unbound and alias(self, t):
            return
        gap = re.fullmatch(DELTA, t)
        if gap and old:
            self.add_gap(*old, *gap.groups())
            return
        combined = rf'({COUNT})(触限|越限|限内|超差|超限)'
        if re.fullmatch(rf'(?:{combined}){{2,3}}', t):
            for count, predicate in re.findall(combined, t):
                self.cardinal(count + '处' + predicate)
            return
        if self.next_gap:
            named = re.fullmatch(
                rf'm(\d+)(?:=|的)?(?:实测值?|读数)?(?:为)?({DECIMAL})?((?:{DIRECTION}){SIDE}{V})', t
            )
            if named:
                i = int(named[1])
                if self.bind([i]):
                    if named[2]:
                        self.group([i], '实测' + named[2], True)
                    self.boundary(i, named[3], True)
                return
        if self.reading(t):
            return
        if re.match(r'^(?:m\d+|[前后]' + COUNT + ROW + ')', t):
            self.implicit = []
            self.unbound = False
        if self.unbound and STATE.fullmatch(normalize_state(t)):
            self.hold('上一读数不能唯一定位，本句需确认对象')
            return
        if self.implicit and self.current == self.implicit and self.propositions(self.current, t):
            return
        if (
            self.current
            and re.match('不算|不能算|未算|不应算|并不算|非严格', t)
            and self.propositions(self.current, t)
        ):
            return
        if self.current and re.fullmatch(
            '(?:不能|不得|不应)(?:因为|因)(?:偏差|误差|差值|偏离|超差量)(?:很小|小|微小|不大)(?:就)?(?:当作|当成|算作|算|视为|判为)(?:严格)?限内',
            t,
        ):
            self.check_state(self.current, '并非限内')
            return
        if (
            len(self.current) == 1
            and self.current[0] in self.values
            and self.next_gap
            and self.boundary(self.current[0], t, True)
        ):
            return
        margin = re.fullmatch(
            rf'(?:所有测点|全表|本件)?(?:的)?(最小|最大)(?:余量|安全余量|剩余余量)(?:为|是)?({V})',
            t,
        )
        if margin:
            ids = self.current if len(self.current) > 1 and t.startswith('最') else self.all
            if not all(i in self.values for i in ids):
                self.hold('点号不明')
                return
            amounts = [min(x - lo, hi - x) for lo, hi, x in (self.values[i] for i in ids)]
            if min(amounts) < 0:
                self.hold('存在越限点，需要明确余量的方向')
                return
            expected = (min if margin[1] == '最小' else max)(amounts)
            q = quantity(margin[2], unit)
            self.active = list(ids)
            self.add('余量极值', t, fmt(expected), None if q is None else q == expected)
            return
        head = re.fullmatch(rf'({COUNT}){ROW}中(m\d+)(?:=)?({DECIMAL})(.+)', t)
        if head:
            self.total(head[1])
            self.group(self.selected(head[2]), '实测' + head[3] + head[4], True)
            return
        nearest = re.fullmatch(r'(?:其中)?m(\d+)(?:的读数)?(?:最接近|最靠近)([上下]限)', t)
        if nearest:
            i = int(nearest[1])
            if self.bind([i]):
                self.metric([i], '最接近' + nearest[2], unit)
                self.edge = (i, nearest[2])
            return
        super().clause(raw, unit)
