"""Ground language spans against a single inspection table, never against labels."""

from dataclasses import dataclass, field
from decimal import Decimal
from language12 import Word, Clause, word_at, clean
from relations121 import LEXICON
from facts12 import Table

# Noun heads absorb direction morphemes (height is not a comparison).
VOCAB = {
    'dimension': '高度 宽度 长度 深度 厚度 外径 内径 直径 孔径 槽宽 槽深 间距 中心距 孔距 孔边距 端距 边距 壁厚 板厚 台阶高 凸台高 折边高 翻边高 竖边高 横边宽 总长 总宽 键宽 总高 长边 短边 圆角 半径',
    'equal': '等于 等同 重合 相等 持平 等 同值 齐平 正好 恰好 恰为',
    'stateIn': '合格区间 限内 范围内 公差内 公差带内 正常区间 之间 中间',
    'stateOut': '超限 越限 越界 超差 出界',
    'stateEdge': '触边 触限 压线 卡边',
    'sideUp': '上越限 向上越限 上超差 越上限 超上限 越过上限 超出上限',
    'sideDown': '下越限 向下越限 下超差 越下限 超下限 越过下限 低过下限',
    'gap': '相差 差值 差额 差 距 距离 离 尚差 余量',
    'spread': '极差 全距',
    'unitChange': '折合 换算 合计 即为 相当于',
    'both': '上下限 两端',
    'set': '各点 全表 全部 所有 整表 全数 全部测点',
    'reference': '上述 前述 以上 二者 两者 三者 四者 这些 该点 该处',
    'edgeTarget': '碰到 压在 到达 恰达 触及 触 顶到 贴着 压 抵达',
    'joint': '和 与 及 以及 、',
    'hint': '略',
    'stateWord': '属 属于 判 判为 均为 算作',
    'later': '如果 假如 若 拟 预计 目标 纠正后 复测后',
    'minimum': '最低值 最小值 最低',
    'maximum': '最高值 最大值 最高',
}
WORDS = LEXICON | {w: k for k, v in VOCAB.items() for w in v.split()}
MAX_LEN = max(map(len, WORDS))
STAT = {'stateIn', 'stateEdge', 'stateOut', 'sideUp', 'sideDown'}
LIMIT = {'lo', 'hi', 'sideUp', 'sideDown'}


def tokenize(t):
    i = 0
    while i < len(t):
        if t[i] == 'm' and i + 1 < len(t) and t[i + 1].isascii() and t[i + 1].isdigit():
            j = i + 1
            while j < len(t) and t[j].isascii() and t[j].isdigit():
                j += 1
            if j - i <= 4 and not t.startswith('.', j):
                yield Word('id', t[i:j], i, j, int(t[i + 1 : j]))
                i = j
                continue
        w = word_at(t, i, WORDS, MAX_LEN)
        yield w
        i = w.end


def split(line):
    t = clean(line)
    tokens = list(tokenize(t))
    start = 0
    sep = ''
    for i, w in enumerate(tokens):
        boundary = w.role in {'break', 'turn'}
        if w.role == 'joint':
            left = {k.role for k in tokens[start:i]}
            # A list of identifiers is one argument. Complete clauses with separate
            # quantities form distinct arguments, even when joined without commas.
            j = i + 1
            while j < len(tokens) and tokens[j].role not in ('break', 'turn', 'joint'):
                j += 1
            right = {k.role for k in tokens[i + 1 : j]}
            boundary = bool(
                (left & STAT and right & STAT and (right & {'count', 'id', 'size'}))
                or (
                    'size' in left
                    and 'size' in right
                    and not left & {'pair', 'gap'}
                    and (right & {'dimension', 'id'} or (not 'id' in left and right & STAT))
                )
            )
            if left & {'lo', 'hi'} and right & {'lo', 'hi'} and not right & {'id', 'dimension'}:
                boundary = False
        if boundary:
            if i > start:
                yield Clause(t[tokens[start].pos : w.pos], tuple(tokens[start:i]), None, sep)
            start = i + 1
            sep = w.text
    if start < len(tokens):
        yield Clause(t[tokens[start].pos :], tuple(tokens[start:]), None, sep)


@dataclass
class Claim:
    text: str
    ids: tuple
    kind: str
    ok: bool
    reason: str
    active: bool = False
    source: str = '原表复算'
    resolves: bool = True

    def serialize(self, n):
        return dict(
            section=n,
            quote=self.text,
            claim=self.text,
            point=f'M{self.ids[0]:02}' if len(self.ids) == 1 else '',
            scope=list(self.ids),
            semantic=True,
            field=self.kind,
            source=self.source,
            actual=self.reason,
            authority='scoped',
            verdict=('相符' if self.ids else '语义已识别') if self.ok else '矛盾或缺证',
        )


@dataclass
class Span:
    c: object
    checks: list = field(default_factory=list)
    ids: tuple = ()
    anchor: bool = False

    def test(self, name, ok, reason, active=False, ids=None):
        self.checks.append(
            Claim(
                self.c.text, tuple(self.ids if ids is None else ids), name, bool(ok), reason, active
            )
        )

    def passed(self):
        return bool(self.checks) and all(v.ok and v.resolves for v in self.checks)


class Grounder:
    def __init__(self, rows):
        self.t = Table(rows)
        self.rows = self.t.rows
        self.groups = {
            'stateIn': self.t.inside,
            'stateOut': self.t.out,
            'stateEdge': self.t.edge,
            'sideUp': [i for i, s in self.t.side.items() if s > 0],
            'sideDown': [i for i, s in self.t.side.items() if s < 0],
        }
        self.labels = {
            'stateIn': '严格限内',
            'stateOut': '越限',
            'stateEdge': '触限',
            'sideUp': '越上限',
            'sideDown': '越下限',
        }
        self.alias = {}

    def resolve(self, line, n):
        focus = group = ()
        spans = []
        for c in split(line):
            if c.separator not in ('', '、', ',', '与', '和', '及', '以及'):
                focus = group = ()
            frame = Span(c)
            spans.append(frame)
            r = c.roles
            if c.unresolved or r & {
                'ask',
                'hyp',
                'transform',
                'approx',
                'unsupported',
                'intent',
                'condition',
                'later',
                'or',
                'other',
                'after',
                'prior',
            }:
                focus = group = ()
                continue
            if n == 2 and not c.ids and not r & STAT and self.header(frame):
                continue
            if r & {
                'retest',
                'approval',
                'release',
                'control',
                'pending',
                'process',
                'done',
                'cause',
                'blame',
            }:
                continue
            if not c.ids and self.summary(frame, focus):
                continue
            ids = tuple(c.ids)
            if not set(ids) <= self.rows.keys() or len(set(ids)) != len(ids):
                focus = group = ()
                continue
            if (
                len(ids) == 1
                and len(focus) == 1
                and ids != focus
                and len(c.words('size')) == 1
                and (r & {'compare', 'gap'} or c.tokens[0].text in ('与', '和'))
            ):
                # A comparator is not a change of subject.
                ref = c.words('id')[0]
                value = c.words('size')[0]
                if ref.pos < value.pos and not r & LIMIT and ('compare' in r or 'gap' in r):
                    subject = focus[0]
                    other = ids[0]
                    delta = self.rows[subject][2] - self.rows[other][2]
                    ok = (
                        abs(delta) == value.value
                        and ('up' not in r or delta > 0)
                        and ('down' not in r or delta < 0)
                    )
                    frame.ids = (subject, other)
                    frame.test('测点比较', ok, f'M{subject:02} − M{other:02} = {delta} μm', False)
                    continue
            if not ids and n == 2 and not (c.words('count') and 'dimension' not in r):
                ids = self.by_value(c)
            frame.anchor = bool(ids)
            if ids:
                group = (
                    tuple(dict.fromkeys(group + ids))
                    if c.separator in ('、', ',', '与', '和', '及', '以及')
                    else ids
                )
                focus = ids
            elif 'set' in r and not r & {'size', 'gap'}:
                ids = tuple(self.t.all)
            elif r & {'all', 'reference', 'pair'} and len(group) > 1:
                ids = group
            else:
                ids = focus
            if not ids:
                continue
            frame.ids = ids
            self.evaluate(frame, n)
            if (
                frame.anchor
                and 'all' in r
                and len(group) > len(ids)
                and c.separator in ('、', '和', '与', '及')
                and len(c.words(*STAT)) == 1
            ):
                st = c.words(*STAT)[0].role
                frame.test(
                    '并列范围',
                    all(i in self.groups[st] for i in group),
                    '并列主语逐一核对' + self.labels[st],
                    False,
                    group,
                )
            if (
                frame.passed()
                and n == 2
                and frame.anchor
                and len(ids) == 1
                and len(c.words('dimension')) == 1
            ):
                self.alias.setdefault(c.words('dimension')[0].text, set()).add(ids[0])
            if not c.ids and not frame.anchor and not frame.checks and 'size' in r:
                focus = group = ()
            if 'size' in r and not frame.checks:
                focus = group = ()
        return spans

    def by_value(self, c):
        sizes = c.words('size')
        if not sizes:
            return ()
        w = sizes[0]
        if any(
            t.pos < w.pos
            for t in c.words(
                'lo',
                'hi',
                'sideUp',
                'sideDown',
                'gap',
                'up',
                'down',
                'unitChange',
                'stateOut',
                'edgeTarget',
                'compare',
                'equal',
            )
        ):
            return ()
        if not c.roles & {'dimension', 'observed'} and (w == c.tokens[0] or not c.text[0].isalpha()):
            return ()
        found = [i for i, (_, _, x) in self.rows.items() if x == w.value]
        return tuple(found) if len(found) == 1 else ()

    def header(self, f):
        c = f.c
        sizes = c.words('size')
        cnt = c.words('count')
        if len(cnt) > 1 or cnt and cnt[0].value != len(self.rows):
            return False
        if not cnt and (not sizes or not c.roles & {'tolerance', 'first'} and '规格' not in c.text):
            return False
        if not sizes and not c.roles & LIMIT:
            f.test('测点总数', True, f'原表共 {len(self.rows)} 行', ids=self.t.all)
            return True
        if len(sizes) != 2 or not (c.words('range') or any(w.text in ('到', '-') for w in c.tokens)):
            return False
        v = [w.value for w in sizes]
        if any([l, h] != v for l, h, x in self.rows.values()):
            return False
        f.test(
            '共用区间',
            True,
            f'{len(self.rows)} 点均使用 {int(v[0])} 至 {int(v[1])} μm',
            ids=self.t.all,
        )
        return True

    def summary(self, f, focus):
        c = f.c
        r = c.roles
        cnt = c.words('count')
        sizes = c.words('size')
        states = c.words(*STAT)
        if not r & {'set', 'spread'} and not cnt:
            return False
        if 'deny' in r or 'range' in r or 'dimension' in r:
            return False
        if (
            len(sizes) == 1
            and 'spread' in r
            and not states
            and (not cnt or cnt[0].value == len(self.rows))
        ):
            vals = [x for a, b, x in self.rows.values()]
            gap = max(vals) - min(vals)
            f.test(
                '全表极差',
                sizes[0].value == gap,
                f'最大值 {max(vals)} − 最小值 {min(vals)} = {gap} μm',
                True,
                self.t.all,
            )
            return True
        if not sizes and len(states) == 1 and not r & {'hi', 'lo', 'gap'}:
            state = states[0].role
            target = self.groups[state]
            if (
                len(cnt) == 1
                and '号' not in cnt[0].text
                and not focus
                and not r & {'all', 'set', 'reference'}
                and not any(t.text == '第' for t in c.tokens)
            ):
                f.test(
                    '分状态计数',
                    cnt[0].value == len(target),
                    f'原表{self.labels[state]}共 {len(target)} 处',
                    True,
                    self.t.all,
                )
                return True
            if 'set' in r or (len(cnt) == 1 and cnt[0].value == len(self.rows) and 'all' in r):
                f.test(
                    '全表状态',
                    len(target) == len(self.rows),
                    f'核对全表{self.labels[state]}，实际符合 {len(target)}/{len(self.rows)}',
                    False,
                    self.t.all,
                )
                return True
        return False

    def evaluate(self, f, n):
        c = f.c
        r = c.roles
        ids = f.ids
        sizes = c.words('size')
        vals = [w.value for w in sizes]
        actual = [self.rows[i][2] for i in ids]
        states = c.words(*STAT)
        limits = c.words(*LIMIT)
        cnt = c.words('count')
        if len(cnt) > 1 or cnt and cnt[0].value != len(ids):
            return
        if 'range' in r or 'pair' in r and len(ids) < 2:
            return
        if not limits and len(ids) == 1 and len(vals) == 3 and len(c.words('up', 'down')) == 1:
            op = c.words('up', 'down')[0]
            i = ids[0]
            if sizes[0].pos < op.pos < sizes[1].pos and vals[1] in self.rows[i][:2]:
                delta = actual[0] - vals[1]
                ok = (
                    actual[0] == vals[0]
                    and abs(delta) == vals[2]
                    and (delta > 0 if op.role == 'up' else delta < 0)
                )
                f.test('端点关系', ok, f'实测 {actual[0]} − 基准 {vals[1]} = {delta} μm', True)
            return
        if 'deny' in r:
            if (
                len(limits) != 1
                or len(ids) != 1
                or len(vals) > 1
                or not c.words('up', 'down')
                or len(c.words('deny')) != 1
            ):
                return
            l = limits[0]
            rel = c.words('up', 'down')[0]
            if c.words('deny')[0].pos >= rel.pos or rel.pos > l.pos:
                return
            boundary = self.rows[ids[0]][int(l.role == 'hi')]
            if vals and vals != [boundary]:
                return
            delta = actual[0] - boundary
            ok = delta <= 0 if rel.role == 'up' else delta >= 0
            f.test('否定比较', ok, f'实测相对{l.text}的有符号差为 {delta} μm', True)
            return
        if len(states) > 1:
            return
        if len(ids) > 1 and limits and len(limits) == len(ids) and 'pair' in r:
            if vals and len(vals) != len(ids):
                return
            if not r & {'equal', 'edgeTarget', 'eq'}:
                return
            expected = [self.rows[i][int(w.role == 'hi')] for i, w in zip(ids, limits)]
            f.test(
                '逐点配对',
                actual == expected and (not vals or expected == vals),
                f'按声明顺序，实测 {actual}，所指端点 {expected} μm',
            )
            return
        if len(limits) > 1:
            return
        if 'compare' in r or (len(ids) > 1 and r & {'up', 'down', 'gap'}):
            return
        if len(ids) == 1 and limits:
            i = ids[0]
            a, b, x = self.rows[i]
            w = limits[0]
            bound = b if w.role in ('hi', 'sideUp') else a
            delta = x - bound
            before = [v.value for v in sizes if v.pos < w.pos]
            after = [v.value for v in sizes if v.pos > w.pos]
            if len(before) > 1 or len(after) > 2:
                return
            if len(c.words('up', 'down')) > 1:
                return
            sign = 1 if r & {'up', 'sideUp'} else -1 if r & {'down', 'sideDown'} else 0
            if (
                sign
                and w.role == 'lo'
                and any(op.text in ('超过', '超出', '超') for op in c.words('up'))
            ):
                return
            if not sign and not r & {'gap', 'equal', 'edgeTarget', 'eq', 'stateEdge'}:
                return
            if before and not f.anchor:
                return
            if c.ids and w.role in ('sideUp', 'sideDown') and after and w.pos < c.words('id')[0].pos:
                if len(after) != 1 or not ('(' in c.text or '实测' in c.text):
                    return
                before, after = after, []
            if len(after) == 2 and (after[0] == after[1] or '(' in c.text or '即' in c.text):
                if after[0] != after[1]:
                    return
                after = after[:1]
            if before:
                f.test(
                    '实测',
                    before == [x],
                    f'M{i:02} 实测 {x} μm',
                    n == 2 and bool(c.ids) and not r & {'gap', 'eq'},
                )
            ok = True
            if sign:
                ok = sign * delta > 0
            elif 'gap' not in r:
                ok = delta == 0
            if len(after) == 2:
                ok &= after == [bound, abs(delta)]
            elif after:
                ok &= after[0] in (bound, abs(delta)) if sign or 'gap' in r else after == [bound]
            if not sign and 'gap' in r and not after:
                return
            f.test(
                '端点关系',
                ok,
                f'M{i:02} 实测 {x} − 限值 {bound} = {delta} μm',
                len(after) == 2 and bool(sign) and n == 2 and ('gap' not in r),
            )
        elif len(ids) > 1 and limits:
            if not r & {'equal', 'edgeTarget', 'eq', 'pair', 'stateEdge'}:
                return
            bound = [self.rows[i][int(limits[0].role == 'hi')] for i in ids]
            if len(vals) not in (0, len(ids)):
                return
            f.test(
                '共用端点',
                actual == bound and (not vals or actual == vals),
                f'逐点实测 {actual}，对应端点 {bound} μm',
            )
        elif vals:
            if r & {
                'gap',
                'up',
                'down',
                'spread',
                'width',
                'midpoint',
                'maximum',
                'minimum',
                'tolerance',
                'baseline',
            }:
                return
            if len(vals) != len(ids) or not f.anchor and 'unitChange' not in r:
                return
            if not f.anchor and 'unitChange' in r and vals != actual:
                return
            if states and states[0].pos < sizes[0].pos and states[0].role == 'stateOut':
                return
            f.test('实测', actual == vals, f'按原文顺序原表实测 {actual} μm')
        if states:
            state = states[0].role
            ok = all(i in self.groups[state] for i in ids)
            f.test(
                '局部状态',
                ok,
                '按当前测点集合核对' + self.labels[state] + '，实测 ' + str(actual) + ' μm',
            )
