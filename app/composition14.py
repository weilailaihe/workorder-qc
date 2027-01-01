"""Bind predicate values to sets with an explicit discourse scope.
A shifted quantity and a direct reading belong to different coordinate systems."""

from algebra14 import values, proximity, side, excess, IDENT
from language12 import clean, count
from scope14 import clauses, ORD, positions, flags
from review12 import RISK, OPEN
from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Claim:
    text: str
    members: tuple
    op: str
    ok: bool
    why: str
    active: bool = True


def infer(board, line):
    pts = board.points
    n = len(pts)
    domain = tuple(range(1, n + 1))
    group = domain
    last = ()
    used = set()

    def certificate(operator, ok, indices, desc):
        return Claim(s, tuple(indices), operator, ok, desc)

    def pair(head):
        return tuple(domain[:2] if head else domain[-2:])

    for s in clauses(line):
        refs = [positions(m, n) for m in ORD.finditer(s)]
        if not refs:
            refs = [count(m[1]) for m in IDENT.finditer(s) if m.start() > 0 and s[m.start() - 1] == '第']
        if not all(i and 1 <= i <= n for i in refs):
            last = ()
            continue
        if flags(s, '头尾 首尾 首末 一头一尾 两头') and n >= 2:
            group = (1, n)
        elif flags(s, '奇数 单数'):
            group = domain[::2]
        elif flags(s, '双数 偶数'):
            group = domain[1::2]
        elif (
            flags(s, '中间 中部 正中间 中段 当中 夹在当中')
            and not refs
            and n >= 3
            and flags(s, '行 处 格 项 笔 那个 当中 中段')
        ):
            group = (
                domain[1:-1]
                if n <= 4 or flags(s, '余下 剩下 两头 其余')
                else domain[(n - 1) // 2 : n // 2 + 1]
            )
        elif flags(s, '末两 尾两 后两 最后两'):
            group = pair(False)
        elif flags(s, '头两 前两 最前两'):
            group = pair(True)
        elif flags(s, '余下 其余 另外 剩余') and not refs and used:
            group = tuple(i for i in domain if i not in used)
        elif flags(s, '接着 下一处 下一笔 接下来 紧接') and len(last) == 1 and last[0] < n:
            group = (last[0] + 1,)
        elif flags(s, '另一项 另一行 另一处 另一笔 另一个') and len(group) == 2 and len(last) == 1:
            group = tuple(i for i in group if i not in last)
        active = tuple(refs) if refs else group
        if refs:
            used.update(refs)
            if len(refs) > 1:
                group = active
        if not active:
            continue
        last = active
        subset = [pts[i - 1] for i in active]
        v = list(values(s))
        if flags(s, '不 未 无 没 可能 估计 似 约 或 预计 按理 需 复测 若 假设'):
            continue
        if n == 2 and flags(s, '抵 相抵 补足 抵消 对消 一样多 相等') and flags(s, '余 欠 富 裕'):
            ends = (
                [abs(p.x - p.low) for p in pts]
                if '下限' in line
                else [abs(p.x - p.high) for p in pts] if '上限' in line else []
            )
            if ends:
                yield certificate(
                    '余缺相抵', ends[0] == ends[1], domain, f'两点到指定端的距离为 {ends} 微米'
                )
        if len(active) == 1 and (refs or flags(s, '中间 中段 另一项 另一处 接下来')):
            p = subset[0]
            if (
                len(v) == 1
                and flags(s, '冒出 超出 多出 超上 欠 多了 低出 高出 超大 超小')
                and not flags(s, '比 排前 原先 加上 减去 纸面 再')
            ):
                if flags(s, '上限 上沿 下限 下沿') and v[0] in (p.low, p.high):
                    continue
                if '厘米' in s or '微米' in s or '丝' in s:
                    yield certificate('越限幅度', v[0] == excess(p), active, p.describe())
            if (
                flags(s, '触 顶到 正压 紧贴 踩线')
                and flags(s, '上边 下边 上限 下限 上沿 下沿')
                and not v
                and not flags(s, '还差 再 以后 后会 才')
            ):
                if '上' in s and '下' in s:
                    continue
                target = p.high if '上' in s else p.low
                yield certificate('端点归属', target == p.x, active, p.describe())
        if (
            len(active) > 1
            and flags(s, '各 都 均')
            and len(v) == 1
            and flags(s, '距 离')
            and flags(s, '下限 上限')
            and not flags(s, '最高 最低 最大 最小 余下')
        ):
            expected = [abs(p.x - (p.low if '下限' in s else p.high)) for p in subset]
            if flags(s, '单数 双数 奇数 偶数') or len(active) < n and len(set(active)) == len(active):
                yield certificate(
                    '同组端距', all(d == v[0] for d in expected), active, f'各自距端点 {expected} 微米'
                )
        if flags(s, '头尾 首末 首尾') and flags(s, '触边 触线 压线 贴边') and not flags(s, '后 再'):
            yield certificate(
                '子集边界',
                all(p.state.startswith('触') for p in subset),
                active,
                '首末点分别为' + ','.join(p.state for p in subset),
            )
        if (
            len(active) < n
            and flags(s, '在范围里 在限内 在界内 夹在两限之间')
            and not v
            and flags(s, '都 均 余下 剩余')
            and not refs
        ):
            yield certificate(
                '子集范围',
                all(p.state == '严格限内' for p in subset),
                active,
                '子集状态为' + ','.join(p.state for p in subset),
            )
        if len(v) == 1 and flags(s, '合计 总和 差了 抬高 降低 同步 多出'):
            if flags(s, '同步') and len(pts) >= 2:
                shift = [abs(b.x - a.x) for a, b in zip(pts, pts[1:])]
                if shift[0] == v[0]:
                    yield certificate('步距', True, domain, '首两行步距符合，需核对所指区段')


def contextual(board, draft, f):
    s = clean(f['quote'])
    n = f['section']
    if (
        n == 8
        and s.strip('。').startswith(('未同意', '未批准', '不许可', '暂不批准', '尚未批准'))
        and not flags(s, '仍 但 也 已 直接 就 先行 却')
    ):
        return '前置否定限制了批准行为'
    if n != 2:
        return
    line = clean(draft[1])
    nums = list(values(s))
    kind = f['field']
    if kind in ('实测', '上限', '下限', '端点状态', '区间'):
        if (
            flags(s, '会 才 还差 即可')
            and flags(s, '碰 到达 触 压线 达到 贴边')
            and nums
            and not flags(s, '实测 读数 已')
        ):
            if any(v == proximity(p) for p in board.points for v in nums):
                return '假设位移与当前读数需要区分'
        if (
            kind == '实测'
            and len(nums) == 1
            and flags(s, '多出 剩 加 减 冒出 超大 超小 还余 抬高')
            and not flags(s, '实测 读数')
        ):
            distances = {abs(p.x - end) for p in board.points for end in (p.low, p.high)}
            margins = [excess(p) for p in board.points if excess(p)]
            if len(margins) == 2:
                distances.add(abs(margins[0] - margins[1]))
            if nums[0] in distances:
                return '属于相对变化量，需核对比较基准'
        if flags(s, '接下来 下一处 下一项 接着') and kind in ('上限', '下限') and nums:
            if any(excess(p) == nums[0] for p in board.points):
                return '序位发生切换，不能直接沿用上一点'
    for claim in infer(board, line):
        if claim.ok and claim.text == s and kind in ('区间', '上限', '下限', '实测', '端点状态'):
            return claim.why
    return None


def issues(board, draft):
    for claim in infer(board, clean(draft[1])):
        if not claim.ok:
            yield dict(
                section=2,
                field=claim.op,
                claim=claim.text,
                quote=claim.text,
                actual=claim.why,
                point='',
                scope=list(claim.members),
                source='原表范围与测量关系',
                verdict=RISK,
                authority='relations',
            )
