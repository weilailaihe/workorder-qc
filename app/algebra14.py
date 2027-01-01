"""Computed comparison domains: extrema, ranking, excess, spacing, ratios and counts."""

from dataclasses import dataclass
from decimal import Decimal
from language12 import clean, count
from scope14 import flags, ORD, positions, clauses
from review12 import RISK
import re

QUANTITY = re.compile(
    r'(?<![m0-9.])([0-9]+(?:\.[0-9]+)?|[零一二三四五六七八九十百两半]+)(?:个)?(毫米|微米|丝|厘米|μm|mm|cm)'
)
IDENT = re.compile(r'(?:第)?([一二两三四五六七八九十0-9]+)(?:号|处|项|格|行|笔|点)')
SIMPLE = '一二三四五六七八九'


def value(s):
    if s == '半':
        return Decimal('.5')
    if s == '两':
        return 2
    if s[0].isdigit():
        return Decimal(s)
    return count(s)


def values(s):
    for m in QUANTITY.finditer(s):
        n = value(m[1])
        if n is not None:
            yield n * {
                '丝': 10,
                '毫米': 1000,
                '微米': 1,
                '厘米': 10000,
                'mm': 1000,
                'cm': 10000,
                'μm': 1,
            }[m[2]]


def excess(p):
    return max(p.low - p.x, p.x - p.high, 0)


def side(p):
    return int(p.x > p.high) - int(p.x < p.low)


def proximity(p):
    return min(abs(p.high - p.x), abs(p.low - p.x))


def aggregate(board, text):
    pts = board.points
    size = len(pts)
    outside = [p for p in pts if excess(p) > 0]
    total = sum(map(excess, pts))
    distances = [proximity(p) for p in pts]
    valueset = [p.x for p in pts]
    measured = 'reading'
    sort = None
    reverse = False
    focus = []
    for c in clauses(text):
        if flags(c, '假如 调整后 拟 复测后 可能 约为 或许 没算 未算 不确定 难说'):
            continue
        indices = [positions(m, size) for m in ORD.finditer(c)]
        ids = indices or [count(m[1]) for m in IDENT.finditer(c)]
        if not all(i and 1 <= i <= size for i in ids):
            focus = []
            continue
        if ids:
            focus = ids
        v = list(values(c))
        if (
            flags(
                c, '越出 超出 越限 越线 超差 超出去 低出 超大 高出 冒出 越上 越下 多出 偏大 偏小 往外 欠'
            )
            or len(outside) == 2
            and flags(c, '各越 一高一低 一低一高 一处低 一处高')
        ):
            measured = 'excess'
        if flags(c, '排序 由近 从近 由远 从远 由小 从小 由大 从大'):
            reverse = flags(c, '由远 从远 由大 从大')
            sort = [
                (
                    abs(p.x - p.high)
                    if '上限' in c
                    else (
                        abs(p.x - p.low)
                        if '下限' in c
                        else (
                            proximity(p)
                            if flags(c, '近 远')
                            else excess(p) if measured == 'excess' else p.x
                        )
                    )
                )
                for p in pts
            ]
        if sort:
            seq = [
                SIMPLE.index(x) + 1 if x in SIMPLE else int(x) for x in c if x in SIMPLE + '123456789'
            ]
            if sorted(seq) == list(range(1, size + 1)):
                yield c, '测点排序', [sort[j - 1] for j in seq] == sorted(
                    sort, reverse=reverse
                ), '按原表顺序的比较量为 ' + str(sort) + ' 微米'
                sort = None
        if (
            flags(c, '最近 最靠近 最贴近 离边最小 最小余量')
            and len(ids) == 1
            and not flags(c, '上限 下限 上边 下边 最远 各自 都 均 另外')
        ):
            yield c, '距边最小值', distances[ids[0] - 1] == min(
                distances
            ), '各点到最近边界的距离依次为 ' + str(distances) + ' 微米'
        combined = flags(c, '合计 总和 加起来 加在一起 加总 相加 一共 总共 总数 总量')
        if combined and flags(c, '重测 复测 复检 隔离 复量'):
            sizes = re.findall(r'([0-9一二三四五六七八九十两]+)(?:处|个|点|项|行)', c)
            if len(sizes) == 1 and not flags(c, '另加 多测 至少 抽 加测'):
                need = sum(p.state != '严格限内' for p in pts)
                yield c, '必须复测数量', count(sizes[0]) == need, f'触限及越限合计 {need} 处'
        if (
            combined
            and len(v) == 1
            and measured == 'excess'
            and outside
            and not flags(c, '宽 余 距 读数 实测 差值 限内')
        ):
            yield c, '越限量总和', v[0] == total, f'越限量按绝对值合计 {total} 微米'
        if len(outside) == 2 and measured == 'excess':
            ratio = re.search(r'([一二两三四五六七八九十0-9]+)比([一二两三四五六七八九十0-9]+)', c)
            if ratio and flags(c, '比例 之比 比值 按 比为'):
                a, b = map(value, ratio.groups())
                if a and b and not flags(c, '相反 倒过'):
                    left, right = map(excess, outside)
                    yield c, '越限量之比', left * b == right * a, f'按原表顺序越限量分别为 {left} 和 {right} 微米'
            scale = re.search(r'([一二两三四五六七八九十0-9]+)倍', c)
            if scale and flags(c, '头 首 前者') and flags(c, '末 尾 后者') and '比' not in c:
                factor = value(scale[1])
                left, right = map(excess, outside)
                if factor and outside[0].i == 1 and outside[1].i == size:
                    head = next((ch for ch in c if ch in '头首前末尾后'), '')
                    mult = (right, left) if head in '末尾后' else (left, right)
                    yield c, '首尾越限倍数', mult[0] == mult[
                        1
                    ] * factor, f'首尾分别越限 {left} 和 {right} 微米'
        if (
            flags(c, '一高一低 一低一高 一上一下 一大一小')
            and len(outside) == 2
            and flags(c, '高 低')
            and not flags(c, '端点 限内 一样')
            and (measured == 'excess' or all(SIMPLE[p.i - 1] in c for p in outside if p.i <= 9))
        ):
            yield c, '越限方向', side(outside[0]) != side(outside[1]), '越限测点实际为 ' + ','.join(
                p.key + p.state for p in outside
            )
        if (
            size == 3
            and flags(c, '一样 相等 相同 相等 一致')
            and flags(c, '间距 距离 两端 等距')
            and not flags(c, '上限 下限 各自 上边 下边')
        ):
            yield c, '读数等距', max(valueset) + min(valueset) == 2 * sorted(valueset)[
                1
            ], '实测依次为 ' + str(valueset) + ' 微米'
        if flags(c, '头尾 首尾 两端') and not flags(c, '差 距 中间 远 之间'):
            pair = [pts[0], pts[-1]]
            if flags(c, '贴边 压线 触限 贴线') and not flags(c, '未 没 无 不 各差'):
                yield c, '首尾状态', all(p.state.startswith('触') for p in pair), '首尾依次为 ' + pair[
                    0
                ].state + '、' + pair[1].state
            if flags(c, '都越 均越 都超 均超'):
                yield c, '首尾状态', all(excess(p) > 0 for p in pair), '首尾依次为 ' + pair[
                    0
                ].state + '、' + pair[1].state
        if flags(c, '单数 奇数 双数 偶数') and not flags(c, '最后 剩余'):
            focus = [p.i for p in pts if p.i % 2 == int(flags(c, '单数 奇数'))]
        if (
            len(focus) == 2
            and len(v) == 1
            and flags(c, '均 都 各')
            and flags(c, '离 距')
            and flags(c, '上限 下限')
        ):
            ds = [
                abs(pts[i - 1].x - (pts[i - 1].low if '下限' in c else pts[i - 1].high)) for i in focus
            ]
            yield c, '端点距离', all(a == v[0] for a in ds), f'所指测点到端点的距离为 {ds} 微米'


def findings(board, draft):
    for s, name, ok, why in aggregate(board, draft[1]):
        if not ok:
            yield dict(
                section=2,
                claim=s,
                quote=s,
                point='',
                field=name,
                scope=[],
                source='原表关系复算',
                actual=why,
                verdict=RISK,
                authority='aggregate',
            )
