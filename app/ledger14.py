"""Compile the only admissible evidence once. No draft, history, labels or predictions in this layer."""

from dataclasses import dataclass
from decimal import Decimal
from itertools import combinations
import re
from language12 import clean
from frames13 import split
from review12 import RISK


def scalar(value):
    v = Decimal(str(value)) * 1000
    if not v.is_finite() or v != v.to_integral_value():
        raise ValueError('原表必须精确到微米')
    return int(v)


def mm(v):
    return format(Decimal(v) / 1000, '.3f')


def display(v):
    return format(Decimal(v).normalize(), 'f')


def signed(v):
    return ('+' if v > 0 else '') + display(v)


@dataclass(frozen=True)
class Point:
    i: int
    low: int
    high: int
    x: int

    def __post_init__(self):
        if self.low >= self.high:
            raise ValueError('上下限次序有误')

    @property
    def key(self):
        return 'M%02d' % self.i

    @property
    def state(self):
        if self.x < self.low:
            return '越下限'
        if self.x > self.high:
            return '越上限'
        if self.x == self.low:
            return '触下限'
        if self.x == self.high:
            return '触上限'
        return '严格限内'

    @property
    def center(self):
        return Decimal(self.low + self.high) / 2

    @property
    def verdict(self):
        if self.x < self.low:
            return f'低于下限{self.low-self.x}微米'
        if self.x > self.high:
            return f'高于上限{self.x-self.high}微米'
        if self.x == self.low:
            return '等于下限，触限未越限'
        if self.x == self.high:
            return '等于上限，触限未越限'
        return f'严格限内，距下限{self.x-self.low}微米、距上限{self.high-self.x}微米'

    def describe(self, full=False):
        text = f'{self.key} 下限{mm(self.low)} 上限{mm(self.high)} 实测{mm(self.x)}mm({self.x}微米) {self.verdict}'
        if full:
            text += f'，中心{display(self.center/1000)}mm，实测减中心{signed(self.x-self.center)}微米，公差宽{self.high-self.low}微米'
        return text


class Ledger:
    def __init__(self, rows):
        self.points = tuple(Point(i, *map(scalar, row)) for i, row in enumerate(rows, 1))
        if not self.points:
            raise ValueError('缺少首检')
        self.index = {p.key: p for p in self.points}
        self.x = [p.x for p in self.points]

    def extrema(self, op):
        value = op(self.x)
        return '、'.join(p.key for p in self.points if p.x == value)

    def render(self, draft, full=True):
        text = ' '.join(draft)
        lines = []
        for p in self.points:
            s = p.describe(
                full
                and any(
                    w in text
                    for w in (
                        '中心',
                        '中点',
                        '中值',
                        '正中',
                        '偏心',
                        '宽',
                        '中间',
                        '均值',
                        '公差',
                        '中央',
                        '居中',
                    )
                )
            )
            if '厘米' in text or 'cm' in text.lower():
                s += f'，实测{display(Decimal(p.x)/10000)}厘米'
            lines.append(s)
        inside = [p.key for p in self.points if p.state == '严格限内']
        boundary = [p.key for p in self.points if p.state.startswith('触')]
        outside = [p.key for p in self.points if p.state.startswith('越')]

        def group(label, items):
            return f'{label}{len(items)}处' + ('(' + ','.join(items) + ')' if items else '')

        lines.append(
            f'共{len(self.x)}个测点，'
            + '，'.join(
                [
                    group('严格限内', inside),
                    group('触限', boundary),
                    group('越限', outside),
                    group('必须隔离复测', boundary + outside),
                ]
            )
        )
        if full:
            v = Decimal(sum(self.x)) / len(self.x)
            lines.append(
                f'读数最大{self.extrema(max)}，最小{self.extrema(min)}，极差{max(self.x)-min(self.x)}微米，平均{display(v)}微米'
            )
            if len(self.x) <= 8 and any(
                w in text
                for w in (
                    '相差',
                    '高出',
                    '更',
                    '低了',
                    '高了',
                    '差值',
                    '两者',
                    '二者',
                    '比较',
                    '多出',
                    '少了',
                    '相距',
                    '大了',
                    '小了',
                    '比',
                )
            ):
                lines.append(
                    '读数差(微米) '
                    + ' '.join(
                        f'{p.key}减{q.key}={signed(p.x-q.x)}' for p, q in combinations(self.points, 2)
                    )
                )
        return '\n'.join(lines)

    def readings(self, draft):
        """Irreducible contradictions in direct, affirmative ID/reading assignments only.
        Complex operand assignment is kept out of this hard safety layer."""
        line = draft[1]
        for c in split(line):
            if c.unresolved or len(c.ids) != 1 or len(c.tokens) < 3:
                continue
            if c.roles & {
                'deny',
                'or',
                'ask',
                'hyp',
                'approx',
                'later',
                'condition',
                'question',
                'retest',
                'reference',
                'range',
                'gap',
                'pair',
                'joint',
                'unitChange',
                'intent',
                'pending',
            }:
                continue
            ref, verb, v = c.tokens[:3]
            if (
                ref.role != 'id'
                or verb.text not in ('实测', '读数', '实测值', '测得', '为', '测量值')
                or v.role != 'size'
            ):
                continue
            if len(c.words('size')) > 1 or '厘米' in c.text or 'cm' in c.text or '换算' in c.text:
                continue
            if not 1 <= ref.value <= len(self.points):
                continue
            p = self.points[ref.value - 1]
            if p.x == v.value:
                continue
            yield dict(
                section=2,
                field='实测',
                source='首检原表第%d行' % p.i,
                point=p.key,
                quote=c.text,
                scope=[p.i],
                claim=display(v.value) + ' μm',
                claimedUm=str(v.value),
                actual=str(p.x) + ' μm',
                actualUm=p.x,
                readingUm=p.x,
                lowerUm=p.low,
                upperUm=p.high,
                verdict=RISK,
                authority='direct',
            )


_number = re.compile(r'(?<![a-z0-9.])([0-9]+(?:\.[0-9]+)?)\s*(微米|毫米|厘米|μm|mm|cm)?(?![.0-9])', re.I)


def quantities(raw):
    for m in _number.finditer(clean(raw)):
        unit = (m[2] or '').lower()
        if '.' not in m[1] and not unit:
            continue
        yield Decimal(m[1]) * ({'微米': 1, 'μm': 1, '厘米': 10000, 'cm': 10000}.get(unit, 1000))


def risks(ledger, draft):
    return list(ledger.readings(draft))
