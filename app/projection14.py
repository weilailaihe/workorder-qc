"""Typed evidence index. Parse selectors before choosing an operation.
Predicates backed by a single domain may produce a new conflict. Multi-domain
ambiguity cannot turn an unsupported read into an observed measurement.
"""

from itertools import combinations
from collections import defaultdict
from fractions import Fraction as F
from dataclasses import dataclass
import re
from language12 import clean, count
from review12 import RISK, OPEN
from matrix14 import literals, mode, ext, problem, UNIT, MAG, scale
from scope14 import flags, ORD, positions
from ledger14 import mm

GROUP = {
    '均值': '平均 均值 均数',
    '极差': '相差 差值 跨度 极差 相距 间隔 相隔 之差 实测差',
    '合计': '之和 合计 相加 总和',
    '最大': '最大 最高 最长',
    '最小': '最小 最低 最短',
}
STATES = {
    '触上限': '压上限 落在上限 触上限 贴上限 等于上限 触及上限',
    '触下限': '压下限 触下限 贴下限 等于下限 触及下限',
    '越上限': '超过上限 高于上限 超上限 越上限',
    '越下限': '低于下限 跌破下限 超下限 越下限',
    '触': '压线 触限 碰线 贴线',
    '越': '超差 越限 超限 越线',
    '严格': '限内 严格在内',
}


def average(v):
    return sum(v, F(0)) / len(v)


OPS = {'均值': average, '合计': sum, '极差': lambda a: max(a) - min(a), '最大': max, '最小': min}


def rows(t, P):
    items = []
    for m in ORD.finditer(t):
        i = positions(m, len(P))
        if i and 0 < i <= len(P) and i not in items:
            items.append(i)
    if len(items) < 2:
        m = re.search(
            r'(?:第)?([一二两三四五六七八九1-9])(?:、|和|与|及|跟|同)(?:第)?([一二两三四五六七八九1-9])(?:[号笔项点行格处]|的|实测|平均)',
            t,
        )
        if m:
            pair = [count(v) for v in m.groups()]
            if all(0 < i <= len(P) for i in pair):
                items = pair
    area = re.search(r'(前|头|后|末)([一二两三四五六七八九1-9])(?:[项笔点行格处个]|个?测点)', t)
    if '首尾' in t or '头尾' in t:
        return (P[0], P[-1])
    numbers = re.findall(r'第([一二三四五六七八九1-9])', t)
    if len(numbers) >= 2 and not flags(t, '排第 倒数') and all(count(x) <= len(P) for x in numbers):
        items = [count(x) for x in numbers]
    if area and not items:
        k = count(area[2])
        return P[:k] if area[1] in '前头' else P[-k:]
    return tuple(P[i - 1] for i in items)


def values(t):
    for m, v in literals(t):
        yield m.start(), v
    for m in re.finditer(r'(?<![\d.])\d{1,6}\.\d{1,6}(?![\d.]|个?(?:微米|μm|um|毫米|mm|厘米|cm|丝))', t):
        yield m.start(), F(m[0]) * 1000


def fields(s):
    return [k for k, w in GROUP.items() if flags(s, w)]


def plain(t):
    return mode(t) and not flags(
        t,
        '不能 没有 不全 仅凭 只是待 仅为 作为假设 假定 假说 恐怕 预期 暂不 未必 看能否 尚未 是否 暂按 不算 不必 未见 不确定 需要核对',
    )


@dataclass(frozen=True)
class Expr:
    kind: str
    rows: tuple
    actual: F
    expected: F
    quote: str

    def render(self):
        keys = '、'.join(p.key for p in self.rows)
        return f'{keys}的{self.kind}为{self.actual}微米，稿件为{self.expected}微米'


class Index:
    def __init__(self, board):
        self.P = board.points
        self.map = defaultdict(set)
        for p in self.P:
            for k, v in [
                ('实测', p.x),
                ('端点', p.low),
                ('端点', p.high),
                ('中心', p.center),
                ('偏差', p.x - p.low),
                ('偏差', p.high - p.x),
                ('偏差', p.x - p.center),
                ('带宽', p.high - p.low),
            ]:
                self.map[k].add(abs(F(v)))
        for a, b in combinations(self.P, 2):
            self.map['差'].add(abs(a.x - b.x))
            self.map['均值'].add(average([a.x, b.x]))
        self.map['均值'].add(average([p.x for p in self.P]))

    def compile(self, text):
        P = self.P
        N = len(P)
        last = ()
        previous = None
        history = []
        for c in re.split('[，,。;；]', text):
            if not c:
                continue
            subject = rows(c, P)
            ops = fields(c)
            if flags(c, '依次 逐行 逐点 每一 各自 全表 全部 所有') or any(
                (str(N) + n in c or ('零一二三四五六七八九'[N] + n in c if N < 10 else False))
                for n in ('行实测', '个数', '点实测', '处实测', '数均值', '个测点')
            ):
                last = P
            if flags(c, '减去 扣去 扣除') and flags(c, '下限 下界'):
                previous = lambda p: p.x - p.low
            if not plain(c):
                continue
            if ops:
                k = ops[0]
                off = max(c.find(w) + len(w) for w in GROUP[k].split() if w in c)
                nums = [v for pos, v in values(c) if pos >= off]
                selected = subject if len(subject) >= 2 else last if len(last) >= 2 else P
                if k in ('最大', '最小') and len(subject) == 1 and flags(c, '实测 读数'):
                    if (
                        not flags(c, '距 离 差 上限 下限 接近 允许 次 之一 余量')
                        and flags(c, '为 的是 是 出在 对应')
                        and not flags(text, '去掉 不含 除去 仅看 仅算 只看')
                    ):
                        yield Expr(k, P, OPS[k]([p.x for p in P]), subject[0].x, c)
                if len(subject) == 3 and k == '均值' and flags(c, '是 等于') and not nums:
                    op = previous or (lambda p: p.x)
                    yield Expr(
                        '两点均值', subject[1:], average([op(x) for x in subject[1:]]), op(subject[0]), c
                    )
                if '极差' in ops and flags(c, '均值 平均') and len(history) >= 2 and len(nums) == 1:
                    yield Expr('均值之差', P, abs(history[-2] - history[-1]), nums[0], c)
                elif (
                    k in ('均值', '极差', '合计')
                    and len(selected) >= 2
                    and not flags(
                        c,
                        '越界 越限 超差 超限 余量 下限 上限 偏差 公差 大于 小于 高于 低于 已有 比 约 不到 至少 超出 高出',
                    )
                    and not flags(text, '剔除 去掉 撇开 掐头 中间两 只算 去头 余下 剩下 其余 除开')
                ):
                    if k == '极差' and len(selected) > 2 and not flags(c, '极差 跨度 最大 最小'):
                        continue
                    value = OPS[k]([(previous(p) if previous else p.x) for p in selected])
                    if k == '均值':
                        history.append(value)
                    if len(nums) == 1 and not (k == '均值' and flags(c, '相差 差了 相隔')):
                        yield Expr(('距下限的' if previous else '') + k, selected, value, nums[0], c)
            if subject:
                last = subject

    def rank(self, text):
        P = self.P
        if flags(
            text, '从小到大 递增 升序 由小到大 从低到高 从大到小 降序 从高到低 递减 由大到小'
        ) and not flags(text, '按偏差 按余量 超差量 越限量'):
            order = sorted(
                P, key=lambda p: p.x, reverse=flags(text, '从大到小 降序 从高到低 递减 由大到小')
            )
            for c in re.split('[，,。;；]', text):
                m = re.search(r'排(?:在)?第?(' + MAG + r')', c)
                refs = rows(c, P)
                if m and len(refs) == 1 and plain(c):
                    ix = count(m[1])
                    if ix and 1 <= ix <= len(P) and order[ix - 1].x != refs[0].x:
                        yield problem(
                            2, c, '实测排序', f'第{ix}位读数为{mm(order[ix-1].x)}毫米', [order[ix - 1].i]
                        )

    def contradict(self, draft):
        P = self.P
        N = len(P)
        for n, t in enumerate(draft, 1):
            s = clean(t)
            if n != 2:
                yield from outside(n, s, P)
            if n == 2:
                for e in self.compile(s):
                    if e.actual != e.expected:
                        yield problem(n, e.quote, e.kind, e.render(), [p.i for p in e.rows])
                yield from self.rank(s)
            for c in re.split('[，,;；。]', s):
                if not plain(c) or flags(
                    c,
                    '复测后 复核后 若 以防 后续 并非 未 不 之前 之后 再测 需要 问题 整改 分析 拟 复检后 试验后',
                ):
                    continue
                refs = rows(c, P)
                if (
                    flags(c, '各占一半 各一半')
                    and flags(c, '越线 超差 越限')
                    and flags(c, '触限 碰线 压线')
                    and flags(s, '统计 全表 总共 所有')
                    and not flags(s, '复测项 待复查 应复查')
                ):
                    if (
                        2 * sum(ext(p) > 0 for p in P) != N
                        or 2 * sum(p.state.startswith('触') for p in P) != N
                    ):
                        yield problem(n, c, '全表占比', '触限和越限未各占全表一半')
                if (
                    flags(c, '另两 其余两 另外两')
                    and flags(c, '上限以外 高于上限 超过上限')
                    and sum(p.x > p.high for p in P) < 2
                ):
                    yield problem(n, c, '越上限计数', '全表越上限的测点不足两处')
                for state, words in STATES.items():
                    if not flags(c, words) or flags(
                        c, '与 否 或 及 分别 其余 另 除 剩 只有 差 比 仍需 待 按 距 离 假如 可能 再量'
                    ):
                        continue
                    matching = [p for p in P if p.state.startswith(state)]
                    if (
                        n != 2
                        and flags(c, '都为 均为 全是 全部都是')
                        and not refs
                        and len(matching) < N
                        and flags(c, '点 项 行 格 处')
                    ):
                        yield problem(n, c, '首检范围', f'原表{N}处中{len(matching)}处符合{state}')
                    if (
                        n != 2
                        and refs
                        and len(refs) <= 2
                        and sum(flags(c, w) for w in STATES.values()) == 1
                        and not flags(c, '重点 原因 对策 调整 需防 以免 避免')
                    ):
                        if any(p not in matching for p in refs) and flags(
                            c, '原来 上次 首检 初测 超上限的 低于下限的 原表'
                        ):
                            yield problem(
                                n,
                                c,
                                '重复引用',
                                ','.join(p.key + p.verdict for p in refs),
                                [p.i for p in refs],
                            )
                    if flags(c, '其他 另两 另外') and not matching:
                        continue
                    if (
                        flags(c, '唯一 只有 仅有 仅为')
                        and len(refs) == 1
                        and flags(c, '触上限 触下限 落在下限 落在上限')
                        and len(matching) > 1
                        and not flags(s, '只看 去掉 其余 之中')
                    ):
                        yield problem(n, c, '唯一性', f'全表{state}共{len(matching)}处')
                    break

    def gate(self, f, draft):
        if f['verdict'] != RISK or f.get('authority') == 'direct':
            return f
        i = f['section']
        c = clean(f['quote'])
        t = clean(draft[i - 1])
        k = f['field']

        def uncertain(why):
            return dict(f, prior=f, verdict=OPEN, actual=why, field='证据绑定待核')

        if i != 2:
            if (
                '“' in t
                and '”' in t
                and flags(t, '预期 期望 目标 假定 举例 禁止填写 不能写')
                and not flags(t.split('”')[-1], '但已 实际 已经')
            ):
                return uncertain('引述与实际结论待区分')
            if (
                i == 5
                and '就' in t
                and not flags(t, '昨 今 早 当时 已')
                and flags(t, '就按 就再 就把 就换')
                and not flags(t, '已经 刚才 好了 换了')
            ):
                return uncertain('条件动作需确认是否已执行')
            return f
        strong = flags(c, '测得 量得 实测为 实测值 读到 读数为 实际为') or bool(
            re.search(r'(?:m\d+|测点\d+|第\d+[处项点])(?:实测|是|为|读数)', c)
        )
        family = fields(c)
        if k == '实测' and not strong:
            numbers = [v for _, v in values(c)]
            if (
                flags(c, '多 少 相比 差 隔 减 加 负 余')
                and any(v in self.map['差'] or v in self.map['偏差'] for v in numbers)
                and not flags(c, '比上限 比下限 超上限 低于下限')
            ):
                return uncertain('存在数值相符的差量解释，请确认运算对象')
            if flags(t, '参照 作基准 作为基准') and flags(c, '多 少 高 低 加 减'):
                return uncertain('可能是相对参照值的差量')
            if family and flags(c, '平均 均值 极差 之差 合计 实测差'):
                return uncertain('统计量不能充当行读数')
        if k == '端点差值' and flags(t, '去掉 剔除 排序') and fields(c):
            return uncertain('需要先排序再取端点差')
        if k in ('上限', '下限', '端点状态', '区间', '中心位置', '分状态计数', '相反越限'):
            if flags(c, '平均 均值 均数 参照') and not flags(c, '实测为 等于下限 等于上限'):
                return uncertain('需比较统计对象与界限')
            if flags(c, '不在 不能全 不全 并非都 都没 均没') and not flags(c, '放行 不在乎'):
                return uncertain('否定范围不一定涵盖全部测点')
            if flags(c, '公差中心 中心线') and not flags(c, '实测为 限内 越限'):
                return uncertain('应按中心偏离量核算')
            if flags(c, '之间') and flags(c, '距 离') and not flags(c, '实测为'):
                return uncertain('检查区间所约束的差量')
            if flags(c, '之间') and len(list(values(c))) == 2 and not flags(c, '规格 公差 限内'):
                return uncertain('读数范围与公差带需要分开')
            if family and flags(t, '排下来 去掉 剔除 从小到大 第二小 第二大') and not strong:
                return uncertain('需明确排序或筛选结果')
            if flags(t, '排序 排下来 第二小 第二大') and not rows(c, self.P):
                return uncertain('排序后不能直接沿用行序')
            if k == '分状态计数' and flags(c, '触限 碰线 压线 越限 超差'):
                states = '触' if flags(c, '触限 碰线 压线') else '越'
                actual = sum(p.state.startswith(states) for p in self.P)
                for m in re.finditer(
                    '(' + MAG + ')[处笔行项点格](?:是|为|属)?(?:触限|碰线|压线|越限|超差)', c
                ):
                    if count(m[1]) == actual:
                        return uncertain('明示数量与原表相同，需查是否另有所指')
        if (
            k == '测点引用'
            and not re.search(r'm\d+|第(\d+)', c)
            and flags(c, '微米 毫米 厘米')
            and rows(c, self.P)
        ):
            return uncertain('量值与点号有歧义')
        return f


def outside(n, s, P):
    """Presupposed event vs. action requested. Re-check embedded quantities."""
    for t in re.split('[。;；,，]', s):
        if not t or flags(
            t,
            '如果 假设 待确认 是否 可能 要是 尚待 需要核 需要查 未知 未能 不能 不得 暂无 尚未 以防 能否 “ 「 ? ？',
        ):
            continue
        if t.startswith(
            (
                '拟',
                '请',
                '等',
                '若',
                '应',
                '建议',
                '假如',
                '待查',
                '没有',
                '不许',
                '不得',
                '还要',
                '可考虑',
                '按要求',
                '需',
                '尚',
                '如',
                '要求',
            )
        ):
            continue
        why = None
        if (
            n == 3
            and flags(t, '搬出 搬到 移到 拿走 移出 放进 放入 转移 装进 点完 查完 清完 挑完 入库 封完')
            and flags(t, '了 已 刚 才 昨 早 过了 完毕')
            and not flags(t, '等 后 再 之前 为了 没 未 才能')
        ):
            why = '位置或处置已经改变'
        if (
            n == 6
            and flags(t, '复查 复测 再验 复量 比过 比对 重检 验过 第二次 重新量')
            and flags(t, '没再 未再 没有再 仍然 一模一样 一致了 不再有 不再出现')
            and not flags(t, '后 需 才 确保 要 目标 期望')
        ):
            why = '已报告复核结果'
        if (
            n in (1, 8)
            and flags(t, '本批 两批 全批 同批 整批 批次 返件 客户 供方')
            and flags(t, '能收 可收 接受了 未外流 均未流出 已收到 全数到位 同意了 已认可 确认过')
        ):
            why = '已断言外部情况或批次状态'
        if (
            n == 8
            and flags(t, '依据 按照 凭 根据 基于 依照')
            and flags(t, '通过的 全过 合格的 复测结果 复查结果 审核结果')
            and not flags(t, '后 将 等 以后 才')
        ):
            why = '引用了未提供的结果'
        if (
            n == 8
            and flags(t, '批准 准许 允许 同意')
            and flags(t, '转序 后序 下一道 下一站 下工序 出货 发运')
            and not flags(t, '后再 才 之后 方可 收到 前 不 未 经')
        ):
            why = '已授权流转'
        if why:
            yield problem(n, t, '前提凭证', why + '，需补相应凭证')
        refs = rows(t, P)
        if (
            len(refs) == 1
            and flags(t, '原来 初检 首检 初测 原先')
            and flags(t, '超 越限 低于下限 高于上限')
        ):
            v = list(literals(t))
            if len(v) == 1 and v[0][1] != ext(refs[0]) and v[0][1] != refs[0].x:
                yield problem(n, t, '原始超差量', refs[0].key + refs[0].verdict, [refs[0].i])
