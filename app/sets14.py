"""Explicit set algebra over row indices. Counts are not treated as indices."""

import re
from language12 import count
from scope14 import clauses, ORD, positions, flags
from review12 import RISK

SIZE = re.compile(r'([0-9一二两三四五六七八九十]+)(?:个测点|个|处|项|行|点|笔|格)')


def findings(board, draft):
    full = set(range(1, len(board.points) + 1))
    named = set()
    for s in clauses(draft[1]):
        refs = {positions(m, len(full)) for m in ORD.finditer(s)}
        if refs:
            if None in refs or not refs <= full:
                named = set()
            else:
                named.update(refs)
            continue
        if flags(
            s,
            '第 、 若 假如 将 预计 再 如果 可能 不是 没有 不算 不能 应 还差 扣除 不得 不代表 并非 并不 不在 无 未 分别 其中 或者',
        ):
            continue
        amounts = list(SIZE.finditer(s))
        if len(amounts) != 1:
            continue
        marker = amounts[0]
        if marker.start() and s[marker.start() - 1] in '第.':
            continue
        size = count(marker[1])
        if not size:
            continue
        group = None
        if flags(s, '剩余 余下 其余 另外') and named and len(full - named) == size:
            group = full - named
        elif len(full) == size and flags(s, '均 都 全部 按 共 皆 一律'):
            group = full
        if not group:
            continue
        rules = []
        if flags(s, '限内 界内 范围中间 公差带内 严格处在 严格落在 严格在 内部 里面'):
            rules.append(('严格限内', lambda p: p.state == '严格限内'))
        if flags(s, '触限 触线 碰边 压线 触边'):
            rules.append(('触限', lambda p: p.state.startswith('触')))
        if flags(s, '越限 超差 超限 越界'):
            rules.append(('越限', lambda p: p.state.startswith('越')))
        if len(rules) != 1 or flags(s, '之间相差 差值 以外 之外 隔离 复测 申请 安排 关注'):
            continue
        label, test = rules[0]
        failed = [p for p in board.points if p.i in group and not test(p)]
        if failed:
            p = failed[0]
            yield dict(
                section=2,
                claim=s,
                quote=s,
                field='集合状态',
                verdict=RISK,
                point=p.key,
                scope=sorted(group),
                actual='所指集合并非全部' + label + '。' + p.describe(),
                source='原表逐点核对',
                authority='set',
            )
