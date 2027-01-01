"""Independent fact extraction for dimensions embedded in prose. Units are integer micrometres."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Evidence:
    kind: str
    ok: object
    reason: str
    ids: tuple = ()
    authority: str = 'fact'
    proactive: bool = False


def sign(x):
    return int(x > 0) - int(x < 0)


def evidence(kind, ok, detail, ids, source='fact', force=False):
    return Evidence(kind, ok, detail, tuple(ids), source, force)


def coords(c):
    if c.ids:
        return c.ids
    prev = c.previous
    while prev and not prev.ids:
        if prev.roles & {'pending', 'process', 'retest', 'approval', 'release', 'other', 'condition'}:
            return []
        prev = prev.previous
    if not prev or prev.roles & {'other', 'condition'}:
        return []
    return prev.ids


class Table:
    def __init__(self, raw):
        self.rows = {i: tuple(int(Decimal(x) * 1000) for x in r) for i, r in enumerate(raw, 1)}
        self.all = list(self.rows)
        self.side = {i: 1 if x > b else -1 if x < a else 0 for i, (a, b, x) in self.rows.items()}
        self.out = [i for i, s in self.side.items() if s]
        self.edge = [i for i, (a, b, x) in self.rows.items() if x in (a, b)]
        self.inside = [i for i, (a, b, x) in self.rows.items() if a < x < b]

    def check(self, c, n):
        r = c.roles
        if c.unresolved:
            return
        if r & {'ask', 'hyp', 'approx', 'transform', 'intent'}:
            return
        ids = coords(c)
        if len(set(ids)) != len(ids) or any(i not in self.rows for i in ids):
            return
        sizes = c.words('size')
        vals = [w.value for w in sizes]
        bounds = c.words('hi', 'lo')
        kinds = c.words('in', 'edge', 'out', 'both')
        points = c.words('id')
        if 'deny' in r:
            if (
                {'out', 'edge', 'or'} <= r
                and c.words('deny')[0].pos < min(w.pos for w in c.words('edge', 'out'))
                and not bounds
                and not vals
            ):
                selected = c.ids or self.all
                if 'count' in r and c.words('count')[0].value != len(selected):
                    return
                return evidence(
                    '状态并集',
                    all(i in self.inside for i in selected),
                    '整组均须严格限内，触限与越限共 '
                    + str(sum(i not in self.inside for i in selected))
                    + ' 处',
                    selected,
                    'negated-state',
                )
            return
        if 'other' in r and c.previous and c.previous.ids and not vals:
            if r & {'in', 'control'}:
                ids = [i for i in self.all if i not in c.previous.ids]
                if ids:
                    return evidence(
                        '剩余范围',
                        all(i in self.inside for i in ids),
                        '排除上文点号后核对剩余点是否严格限内',
                        ids,
                    )
        if not ids:
            if n in (3, 4) and not vals and not bounds:
                if 'opp' in r and r & {'up', 'down', 'out', 'gap'}:
                    if self.high_low():
                        return evidence(
                            '双向越限', True, '原表同时存在高于上限、低于下限的点', self.out
                        )
                if 'count' in r and 'out' in r and len(c.words('count')) == 1:
                    return evidence(
                        '越限数量',
                        len(self.out) == c.words('count')[0].value,
                        f'原表共 {len(self.out)} 处越限',
                        self.all,
                    )
                if (
                    'in' in r
                    and 'all' in r
                    and 'count' in r
                    and c.words('count')[0].value == len(self.all)
                ):
                    return evidence(
                        '全表状态',
                        len(self.inside) == len(self.all),
                        '逐行核对是否严格限内',
                        self.all,
                    )
            if n == 4 and self.out and not bounds:
                if (
                    len(vals) == 1
                    and r & {'gap', 'out'}
                    and not r & {'up', 'down', 'pending', 'condition'}
                ):
                    gaps = [self.margin(i) for i in self.out]
                    return evidence(
                        '越限量', all(g == vals[0] for g in gaps), f'越限点距界限 {gaps} μm', self.out
                    )
                if len(vals) == 2 and {'range', 'out'} <= r:
                    return evidence(
                        '越限点读数范围',
                        all(vals[0] <= self.rows[i][2] <= vals[1] for i in self.out),
                        '核对所有越限读数的区间',
                        self.out,
                    )
            return
        rows = [self.rows[i] for i in ids]
        values = [x for _, _, x in rows]
        if 'range' in r and len(ids) > 1 and len(vals) < 2:
            return
        if (
            'gap' in r
            and not r & {'pending', 'release', 'condition', 'process', 'cause', 'prior', 'after'}
            and not bounds
            and 'retest' not in r
            and not r & {'up', 'down', 'compare'}
        ):
            gaps = c.words('gap')
            if len(gaps) == 1 and len(sizes) and gaps[0].pos < sizes[-1].pos and len(ids) <= 2:
                if (
                    len(ids) == 2
                    and len(vals) == 1
                    and len(points) == 2
                    and points[-1].pos < gaps[0].pos
                    and 'range' not in r
                ):
                    actual = abs(values[0] - values[1])
                    return evidence(
                        '两点差值', actual == vals[0], f'绝对差 {actual} μm', ids, 'difference', True
                    )
                if (
                    len(ids) == 2
                    and len(vals) == 3
                    and len(points) == 2
                    and points[0].pos < sizes[0].pos < points[1].pos < sizes[1].pos < gaps[0].pos
                ):
                    actual = abs(values[0] - values[1])
                    return evidence(
                        '两点差值',
                        values == vals[:2] and vals[2] == actual,
                        f'实测 {values} μm，绝对差 {actual} μm',
                        ids,
                        'difference',
                        True,
                    )
                if len(ids) == 1 and len(vals) == 1 and ids[0] in self.out:
                    actual = self.margin(ids[0])
                    return evidence(
                        '越限差值',
                        actual == vals[0],
                        f'超出界限 {actual} μm，差值与读数分开核对',
                        ids,
                        'difference',
                    )
        # A measurement is still a factual premise inside a proposal.
        if len(ids) == 1 and len(c.ids) == 1 and not bounds and len(vals) == 1 and r & {'up', 'down'}:
            w = c.words('up', 'down')
            if (
                len(w) == 1
                and w[0].text.startswith('偏')
                and points[0].pos < w[0].pos < sizes[0].pos
                and not r & {'compare', 'gap', 'retest'}
            ):
                if not r & {'intent', 'condition', 'after', 'ability'} and self.side[ids[0]]:
                    expected = 1 if w[0].role == 'up' else -1
                    i = ids[0]
                    actual = self.side[i] * self.margin(i)
                    return evidence(
                        '措施中的偏差依据',
                        actual == expected * vals[0],
                        f'M{i:02} 相对越限端点的有符号偏差 {actual} μm，原文为 {expected*vals[0]} μm',
                        ids,
                        'premise',
                        True,
                    )
        if r & {
            'pending',
            'release',
            'retest',
            'approval',
            'process',
            'control',
            'condition',
            'cause',
            'lot',
        }:
            return
        if 'opp' in r and len(ids) >= 2 and not vals and not bounds:
            if all(i in self.out for i in ids):
                return evidence('偏差方向', self.high_low(ids), '核对上下两侧越限方向', ids)
            return
        if len(bounds) > 1 and len(bounds) == len(ids) and 'pair' in r and 'eq' in r:
            actual = [row[1 if w.role == 'hi' else 0] for row, w in zip(rows, bounds)]
            if len(vals) not in (0, len(ids)):
                return
            return evidence(
                '端点配对',
                values == actual and (not vals or vals == actual),
                f'各点所指限值 {actual} μm，实测 {values} μm',
                ids,
                'paired',
            )
        if len(bounds) == 1 and 'eq' in r and not r & {'up', 'down', 'gap'}:
            target = [row[int(bounds[0].role == 'hi')] for row in rows]
            if vals and len(vals) != len(ids):
                return
            valid = target == values and (not vals or vals == values)
            # Only a direct, affirmative endpoint statement may introduce a new block.
            direct = bool(
                points
                and len(ids) == 1
                and not r & {'or', 'compare', 'range', 'pair', 'count', 'other', 'prior'}
                and '、' not in c.text
                and len(c.words('eq')) == 1
                and c.words('eq')[0].text not in ('到', '达', '达到')
                and r
                <= {
                    'id',
                    'text',
                    'eq',
                    'hi',
                    'lo',
                    'observed',
                    'edge',
                    'size',
                    'point',
                    'confirm',
                    'first',
                }
            )
            return evidence(
                '触限端点',
                valid,
                f'{bounds[0].text} {target} μm，实测 {values} μm',
                ids,
                'endpoint',
                direct,
            )
        if (
            len(bounds) == 1
            and len(ids) == 1
            and bool('up' in r) ^ bool('down' in r)
            and not r & {'or', 'range'}
        ):
            i = ids[0]
            a, b, x = rows[0]
            bound = b if bounds[0].role == 'hi' else a
            direction = 1 if 'up' in r else -1
            pre = [w.value for w in sizes if w.pos < bounds[0].pos]
            post = [w.value for w in sizes if w.pos > bounds[0].pos]
            if len(pre) > 1 or len(post) > 2:
                return
            if pre and (not points or points[0].pos > sizes[0].pos):
                return
            delta = x - bound
            valid = sign(delta) == direction and (not pre or pre[0] == x)
            if len(post) == 2:
                valid &= post == [bound, abs(delta)]
            elif post:
                if 'gap' in r:
                    valid &= post[0] == abs(delta)
                else:
                    valid &= post[0] in (bound, abs(delta))
            if 'out' in r:
                valid &= i in self.out
            return evidence(
                '限值与差值',
                valid,
                f'实测 {x} μm，{bounds[0].text} {bound} μm，差 {delta} μm',
                ids,
                'bound-gap',
            )
        if not bounds and not r & {'gap', 'up', 'down', 'or'}:
            if (
                len(vals) >= 2
                and 'range' in r
                and len(c.words('range')) == 1
                and len(vals) - 2 in (0, len(ids))
            ):
                valid = all([a, b] == vals[-2:] and a < x < b for a, b, x in rows) and (
                    len(vals) == 2 or values == vals[:-2]
                )
                return evidence('读数区间', valid, f'实测 {values} μm，逐行核对上下限', ids)
            if vals and len(vals) != len(ids):
                return
            match = not vals or values == vals
            if 'both' in r and '之间' in c.text:
                kinds = c.words('in') or [c.words('both')[0]]
                r = r | {'in'}
            if 'both' in r and not 'in' in r and '端' in c.text:
                valid = (
                    match
                    and all(i in self.edge for i in ids)
                    and any(x == a for a, b, x in rows)
                    and any(x == b for a, b, x in rows)
                )
                return evidence('两侧触限', valid, '分别核对上下端点', ids)
            if len(kinds) == 1 or ('both' in r and 'in' in r):
                state = 'in' if 'in' in r else kinds[0].role
                allowed = {'in': self.inside, 'edge': self.edge, 'out': self.out}.get(state)
                if allowed is None:
                    return
                if not c.ids and len(ids) == 1 and 'all' in r and 'pair' not in r:
                    return
                if not c.ids and c.previous and c.previous.roles & {'deny', 'ask', 'hyp', 'retest'}:
                    return
                return evidence(
                    '状态核实',
                    match and all(i in allowed for i in ids),
                    f'实测 {values} μm，逐点核对状态',
                    ids,
                    'state',
                )
            if len(vals) == len(ids) and not kinds:
                return evidence('读数对应', match, f'原表实测 {values} μm', ids, 'reading')
        if n == 4 and len(ids) == 1 and not vals and not bounds and r & {'up', 'down'}:
            return self.direction(c, ids)

    def direction(self, c, ids):
        return evidence(
            '偏差方向', self.side[ids[0]] == (1 if 'up' in c.roles else -1), '按界限核对偏差方向', ids
        )

    def margin(self, i):
        a, b, x = self.rows[i]
        return max(a - x, x - b, 0)

    def high_low(self, ids=None):
        return {-1, 1} <= {self.side[i] for i in (ids or self.all)}

    def bindings(self, c):
        """Read adjacent, explicitly paired observations before considering a group range."""
        if c.unresolved or c.roles & {
            'deny',
            'intent',
            'condition',
            'transform',
            'hyp',
            'ask',
            'approx',
            'retest',
            'pending',
            'after',
            'compare',
            'gap',
            'or',
            'prior',
            'process',
        }:
            return
        if len(c.ids) < 2 or len(c.ids) != len(set(c.ids)) or not all(k in self.rows for k in c.ids):
            return
        linked = []
        for j, word in enumerate(c.tokens):
            if word.role != 'id':
                continue
            k = j + 1
            while k < len(c.tokens) and (
                c.tokens[k].role == 'observed' or c.tokens[k].text in (' ', '为', '是', '的')
            ):
                k += 1
            if k >= len(c.tokens) or c.tokens[k].role != 'size':
                return
            linked.append((word.value, c.tokens[k]))
        for i, tok in linked:
            actual = self.rows[i][2]
            if tok.value != actual:
                yield evidence(
                    '实测',
                    False,
                    f'第{i}行实测 {actual} μm，原文为 {tok.value} μm',
                    [i],
                    'binding',
                    True,
                )
