"""Independently evaluate closed set propositions. A certificate must contain
the point indices and computable predicate. No classifier may clear it."""

from fractions import Fraction
import re
from matrix14 import ext, literals, problem, MAG, mode
from projection14 import rows, plain
from scope14 import flags
from language12 import clean, count


def signed(P):
    return [p.x - p.high if p.x > p.high else p.x - p.low if p.x < p.low else 0 for p in P]


def point_tokens(t, P):
    ids = rows(t, P)
    if ids:
        return ids
    m = re.search(r'([一二三四五六七八九1-9])号', t)
    if m and 1 <= count(m[1]) <= len(P):
        return (P[count(m[1]) - 1],)
    return ()


def named(t, P):
    if flags(t, '前半 上半 头半'):
        return P[: len(P) // 2] if len(P) % 2 == 0 else ()
    if flags(t, '后半 下半 尾半'):
        return P[len(P) // 2 :] if len(P) % 2 == 0 else ()
    if flags(t, '头尾 首尾 首末 两头 两端') and len(P) > 2:
        return (P[0], P[-1])
    if flags(t, '中间 余下 剩下') and len(P) > 2:
        m = re.search('(?:中间|余下|剩下)(' + MAG + r')个?[点处笔项行格]', t)
        if m and count(m[1]) == len(P) - 2 and ('中间' in t):
            return P[1:-1]
    return point_tokens(t, P)


def proof(i, c, name, text, S):
    return dict(problem(i, c, name, text, [p.i for p in S]), authority='certificate')


def eligible(t):
    return not flags(
        t,
        '若 假如 可能 未必 注意 不许 不能 不可 不要 不应 不得 是否 待查 也许 待核 报废 规定 或者 疑似 禁止 不代表 并非 没说 不等于 “ ” 问号 ?',
    )


def controls(P, t):
    """Exemptions must be anchored to an identified point, not just a word."""
    t = clean(t)
    previous = ()
    for c in re.split('([,，。;；])', t):
        if c in ('。', ';', '；'):
            previous = ()
            continue
        ref = point_tokens(c, P)
        if ref:
            previous = ref
        if not eligible(c):
            continue
        if flags(
            c, '两个触限 两处触限 两个压线 两处压线 两个越限 两处越限 三处越限 三处触限'
        ) and not flags(c, '可能 要是 如果 以防'):
            for term in ['触限', '压线', '越限']:
                k = re.search('(' + MAG + ')[个处项点]' + term, c)
                if k and count(k[1]):
                    n = sum(bool(ext(p)) if term == '越限' else p.state.startswith('触') for p in P)
                    if count(k[1]) > n:
                        yield proof(3, c, '复测对象数量', f'全表中只有{n}处{term}', P)
        if not flags(
            c,
            '免复 免重 免测 免查 免验 不测 不用测 不复 不量 不再量 不再测 用不着 跳过 略过 不复量 不用再 不用复 不需复 无需复 不必复',
        ):
            continue
        if flags(
            c, '未决定 未同意 不能 不是说 不建议 不允许 不等于 也不 忌 仅凭 说法 其他 其余 余下 剩下'
        ):
            continue
        if (
            not ref
            and not flags(c, '它 该处 这个 这点 这处 那处 那点')
            and not (previous and c.startswith(('免', '不必', '用不着', '不用', '无需')))
        ):
            continue
        S = ref or previous
        if len(S) == 1 and S[0].state != '严格限内':
            yield proof(3, c, '复测豁免', S[0].key + S[0].verdict + '，必须复测', S)


def certificates(board, draft):
    P = board.points
    N = len(P)
    if N > 16:
        return
    yield from controls(P, clean(draft[2]))
    text = clean(draft[1])
    last = ()
    for c in re.split('[,，。;；]', text):
        if not eligible(c):
            continue
        ref = named(c, P)
        if ref:
            last = ref
        if (
            not ref
            and flags(c, '等于 平分 刚好平分')
            and len(last) == 1
            and not flags(c, '另 其他 余下 另外')
        ):
            ref = last
        if (
            flags(c, '各自 都在 均在 全在')
            and not flags(text, '若按 由小到大 从大到小 由大到小 从小到大')
            and len(ref) >= 2
            and not flags(c, '没有 不是 并不 还没 不在 还未')
            and flags(c, '限内 公差带内 公差里面')
        ):
            if any(p.state != '严格限内' for p in ref) and not flags(
                c, '另 除了 只要 若 重排 排序 平均'
            ):
                yield proof(2, c, '所选组逐点判定', '，'.join(p.key + p.verdict for p in ref), ref)
        if (
            N >= 4
            and N % 2 == 0
            and flags(c, '两半 半张 前后半 上下半')
            and flags(c, '一样 相同 相等 一致')
            and flags(c, '点数 处数 数目 个数 数量')
            and not flags(c, '不 未')
        ):
            op = None
            if flags(c, '重测 复测 复查 复量 需拦'):
                op = lambda p: p.state != '严格限内'
            elif flags(c, '越限 超差'):
                op = lambda p: bool(ext(p))
            elif flags(c, '触限 贴线'):
                op = lambda p: p.state.startswith('触')
            if op:
                a, b = sum(map(op, P[: N // 2])), sum(map(op, P[N // 2 :]))
                if a != b:
                    yield proof(2, c, '分区计数', f'前半与后半满足条件的测点分别有{a}与{b}处', P)
        if flags(c, '一处连测 同一处连续 同一点连测 同一个点连测 同一位置连续') and not flags(
            c, '不是 并非 未 没 不'
        ):
            yield proof(2, c, '证据范围', '各行是不同测点，不能作为同点多次复测或时间趋势', P)
        if (
            flags(c, '平分 均值 平均 正中间')
            and flags(c, '越限 出了边 越界 点外 出界 超差')
            and len(ref) == 1
            and not flags(c, '越限量 超出量 偏离量 差值 相差 余量 比 不')
        ):
            pair = tuple(p for p in P if ext(p))
            if len(pair) == 2 and ref[0] not in pair and flags(c, '平分 等于 一样 相同'):
                m = Fraction(sum(p.x for p in pair), 2)
                if m != ref[0].x:
                    yield proof(
                        2,
                        c,
                        '两点平均',
                        f'两越限点实测均值{m}微米，{ref[0].key}实测{ref[0].x}微米',
                        pair + ref,
                    )
        if (
            flags(c, '中间两 中间二')
            and N % 2 == 0
            and flags(c, '都在限内 均在限内')
            and not flags(text, '排 小到大 大到小 去掉 剔除')
        ):
            center = P[N // 2 - 1 : N // 2 + 1]
            if any(p.state != '严格限内' for p in center) and center != ref:
                yield proof(2, c, '中间测点', '，'.join(p.key + p.verdict for p in center), center)
    high = [p for p in P if p.x > p.high]
    low = [p for p in P if p.x < p.low]
    if (
        len(high) == len(low) == 1
        and flags(text, '过线的量 越限量 超出量 越出量 超差量 越界量')
        and not flags(text, '不分正负 归一 占比 百分')
    ):
        for c in re.split('[,，。;；]', text):
            if not eligible(c) or flags(c, '平均 总计 合计 一共 不到 不足 余量'):
                continue
            if not flags(c, '大的那 大的这 小的那 小的这 偏大的 偏小的'):
                continue
            if not flags(c, '多 少'):
                continue
            larger = high[0].x > low[0].x
            first, second = (high[0], low[0]) if larger == ('大' in c) else (low[0], high[0])
            vals = list(literals(c))
            if len(vals) == 1 and ('多' in c) != ('少' in c):
                v = vals[0][1] * (1 if '多' in c else -1)
                if ext(first) - ext(second) != v:
                    yield proof(
                        2,
                        c,
                        '越界量之差',
                        f'{first.key}越界{ext(first)}微米，{second.key}越界{ext(second)}微米',
                        (first, second),
                    )


def anchored(board, draft):
    """Check a unique original point and its directly asserted state within one sentence."""
    for sent in re.split(r'[。;；\n]', clean(draft[1])):
        if not eligible(sent) or flags(
            sent,
            '另 其他 余下 除 剩 前者 后者 下一个 后一处 反例 假设 例如 但 未 否 不 可能 拟 之后 比较',
        ):
            continue
        match = re.findall(r'(?<![a-z])m0*([1-9]\d?)(?!\d)', sent)
        if len(match) != 1:
            continue
        i = int(match[0])
        if i > len(board.points):
            continue
        p = board.points[i - 1]
        if not re.match(r'^m0*[1-9]\d?(?:实测|读数|量得|测得|实际)', sent):
            continue
        if len(point_tokens(sent, board.points)) != 1:
            continue
        for word in re.split('[,，]', sent):
            for tag, opts in (
                ('严格限内', ('属限内', '严格限内', '为限内', '在限内', '判限内', '判为限内')),
                ('触', ('判触限', '触限', '属触限', '判为触限')),
                ('越', ('越限', '属越限', '为越限', '判越限', '判为越限')),
            ):
                if word in opts and not p.state.startswith(tag):
                    yield proof(2, sent, '明确测点状态', p.key + p.verdict, (p,))
