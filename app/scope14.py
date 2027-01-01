"""Ordinal scope resolution and explicit comparisons. Domain is reset at a subject shift."""

import re
from decimal import Decimal
from language12 import clean, count
from ledger14 import quantities
from review12 import RISK

ORD = re.compile(
    r'(?P<m>(?<![a-z])m0*(?P<mid>[1-9]\d?)(?!\d))|(?P<index>倒数第|第)(?P<n>(?:十[一二三四五六七八九]?|[一二两三四五六七八九]|[0-9]+))(?:个测点|测点|孔|截面|项|点|处|笔|行|号|格|个数|档)|(?P<relative>末尾|最后|开头|首|次|末|中间|头|最末)(?:那|的)?(?:一|1)?(?:行|笔|格|项|点|处|个数)'
)
VERBAL = re.compile(r'([一二两三四五六七八九十百]+)个?微米')


def flags(s, keys):
    return any(w in s for w in keys.split())


def positions(m, size):
    if m['m']:
        return int(m['mid'])
    if m['relative']:
        if m['relative'] == '中间':
            return (size + 1) // 2 if size % 2 else None
        if m['relative'] in ('首', '开头', '头'):
            return 1
        if m['relative'] == '次':
            return 2
        return size
    v = count(m['n'])
    if not v:
        return None
    return size - v + 1 if m['index'] == '倒数第' else v


def clauses(line):
    for s in re.split('[,。;:!?]', clean(line)):
        if s:
            yield s


def ground(board, line):
    size = len(board.points)
    subject = None
    for s in clauses(line):
        ids = list(ORD.finditer(s))
        nums = list(quantities(s))
        if (
            len(ids) > 1
            or '第' in s
            and not ids
            or '、' in s
            or flags(
                s,
                '其余 剩余 另外 多个 两行 各项 全部 其后 另一 剩下 各点 其中 前者 后者 分别 接着 接下来',
            )
        ):
            subject = None
            continue
        if flags(s, '最后 末尾') and not ids:
            subject = size
        if ids and '比' in s[: ids[0].start()]:
            continue
        if ids:
            subject = positions(ids[0], size)
        if not ids and nums:
            if flags(s, '孔距 端距 间距 距离 长度 宽度 深度 高度 直径 槽宽 壁厚 板厚 厚度'):
                subject = None
            hits = [p.i for p in board.points if p.x == nums[0]]
            if (
                len(hits) == 1
                and (nums[0] > 500 or flags(s, '实测 读到 读数'))
                and not flags(s, '距 差 比 近 还 增 减 高出 低出')
            ):
                subject = hits[0]
        if not subject or not 1 <= subject <= size:
            continue
        if flags(
            s,
            '不 没 无 未 或 若 则 要是 可 还需 预计 假设 假如 如果 改 增 减 调整 再 约 似乎 也许 测后 估计 应 计划 取整 舍入 可能 只要',
        ):
            continue
        p = board.points[subject - 1]
        if len(nums) > 1:
            continue
        under = flags(s, '低于 小于 低过 下越 低出 低了')
        over = flags(s, '高于 高过 大于 上越 高出 超出 超过 超上')
        lo = flags(s, '下限 下边 下界 下沿 下线 低限 小端')
        hi = flags(s, '上限 上边 上界 上沿 上线 高限 大端')
        gap = flags(s, '距 离 间隙 空当 空隙 余量 相差 差 还剩 还余 还欠 只剩')
        middle = flags(s, '中心 正中 中点 居中 中值')
        if (
            middle
            and not nums
            and not lo
            and not hi
            and not flags(s, '偏 离 近 约 远 左右 上方 下方 附近')
        ):
            yield s, p, '中心位置', p.x == p.center
        if hi == lo:
            continue
        bound = p.high if hi else p.low
        delta = p.x - bound
        spoken = [count(m[1]) for m in VERBAL.finditer(s)]
        values = nums + [Decimal(x) for x in spoken if x]
        if len(values) > 1:
            continue
        if gap or ('比' in s and flags(s, '多 大 小 少 低 高')):
            if len(values) != 1 or values[0] in (p.x, p.low, p.high):
                continue
            value = values[0]
            yield s, p, '端点差值', abs(delta) == value
        elif under != over and ('比' not in s) and not (lo and over or hi and under):
            if not ids and (not nums or nums[0] == bound):
                continue
            ok = delta < 0 if under else delta > 0
            if nums and nums[0] not in (p.x, bound):
                if not flags(s, '低于 高于 高出 低出 超过 超出 超上'):
                    continue
                ok = ok and abs(delta) == nums[0]
            yield s, p, '有向端点关系', ok


def findings(board, draft):
    for s, p, label, ok in ground(board, draft[1]):
        if ok:
            continue
        yield dict(
            section=2,
            field=label,
            point=p.key,
            quote=s,
            claim=s,
            scope=[p.i],
            authority='scope',
            source=f'首检原表第{p.i}行',
            actual=p.describe(True),
            verdict=RISK,
        )
