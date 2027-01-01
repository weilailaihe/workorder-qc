"""Pairwise order and measurement subgroups, with an explicit base of comparison."""

from ledger14 import quantities
from scope14 import ORD, clauses, positions, flags
from review12 import RISK


def findings(board, draft):
    active = ()
    extent = False
    for s in clauses(draft[1]):
        if flags(s, '假设 否 可能 需 预计 是否 不确定 如果 复测 调整 之后 拟 再量'):
            continue
        size = len(board.x)
        ids = [positions(m, size) for m in ORD.finditer(s)]
        if not all(i is not None and 1 <= i <= size for i in ids):
            continue
        if flags(s, '头两 前两 最前两'):
            active = (1, 2)
        if flags(s, '末两 最后两 尾两'):
            active = (size - 1, size)
        if flags(s, '比 对照 比较') and flags(
            s, '上限 下限 越线 越限 超差 偏差 冒出 上边 下边 往上 往下'
        ):
            extent = True
        if flags(s, '读数 数值 实测') and not flags(s, '界 上限 下限'):
            extent = False
        if '比' in s and len(ids) == 2 and ids[0] != ids[1]:
            active = tuple(ids)
        if not extent or len(active) != 2 or min(active) < 1 or not ids:
            continue
        if (
            len(ids) > 2
            or any(j not in active for j in ids)
            or flags(s, '小于 大于 低于 高于 不 少于 超过')
            or list(quantities(s))
        ):
            continue
        larger = flags(s, '更大 得多 较大 多些 多一点 大些 更多 高些') or s.endswith('大')
        less = flags(s, '更小 得少 较小 少些 小些 更少') or s.endswith('小')
        if larger == less:
            continue
        p = board.points[ids[0] - 1]
        q = board.points[active[0 if active[1] == p.i else 1] - 1]

        def excess(row):
            return max(row.low - row.x, row.x - row.high, 0)

        a, b = excess(p), excess(q)
        if min(a, b) == 0:
            continue
        if a > b if larger else a < b:
            continue
        yield dict(
            section=2,
            authority='pair',
            point=p.key,
            scope=[p.i, q.i],
            field='越限量比较',
            claim=s,
            quote=s,
            source='原表逐点计算越限量',
            actual=f'{p.key} 越限 {a} 微米，{q.key} 越限 {b} 微米',
            verdict=RISK,
        )
