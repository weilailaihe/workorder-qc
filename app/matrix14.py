"""Typed value domains and group reductions for numerical statements.
Only exact arithmetic. No lookup by document, style or identifiers.
"""

import re
from fractions import Fraction as F
from itertools import combinations
from decimal import Decimal
from language12 import count, clean
from scope14 import flags, ORD, positions
from review12 import RISK, OPEN
from ledger14 import display

UNIT = {'丝': 10, '微米': 1, 'μm': 1, 'um': 1, '毫米': 1000, 'mm': 1000, '厘米': 10000, 'cm': 10000}
MAG = r'(?:\d{1,7}(?:\.\d{1,6})?|半|[零一二两三四五六七八九十]{1,3})'
UNITRE = re.compile(r'(?:(千|百|十)分之)?(' + MAG + r')个?(' + '|'.join(UNIT) + r')')


def scale(t):
    if t == '半':
        return F(1, 2)
    if t[0].isascii():
        return F(t)
    return count(t)


def literals(s):
    for m in UNITRE.finditer(s):
        n = scale(m[2])
        if n is not None:
            yield m, F(n * UNIT[m[3]], {None: 1, '十': 10, '百': 100, '千': 1000}[m[1]])


def problem(i, s, kind, why, refs=()):
    return dict(
        section=i,
        quote=s,
        point='',
        claim=s,
        field=kind,
        source='原表关系复算' if i == 2 else '首检证据范围',
        scope=list(refs),
        actual=why,
        verdict=RISK,
        authority='domain',
    )


def ext(p):
    return max(p.low - p.x, p.x - p.high, 0)


def domains(P):
    yield '越', tuple(p for p in P if ext(p))
    yield '触', tuple(p for p in P if p.state.startswith('触'))
    yield '内', tuple(p for p in P if p.state.startswith('严格'))
    yield '全', P


def distances(P):
    s = set()
    for p in P:
        s.update([abs(p.x - p.low), abs(p.x - p.high), abs(p.x - p.center), p.high - p.low])
    for p, q in combinations(P, 2):
        for f in (
            lambda p: p.x,
            lambda p: p.high,
            lambda p: p.low,
            ext,
            lambda p: p.x - p.low,
            lambda p: p.high - p.x,
        ):
            s.add(abs(f(p) - f(q)))
    return s


def group(s):
    for k, ws in [
        ('越', '越限 超限 越线 出界 超出 超差 超标 跑出去 限外 带外 越界'),
        ('触', '触限 压线 贴线 碰线 卡线'),
        ('内', '限内 严格在内'),
    ]:
        if flags(s, ws):
            return k
    return None


def mode(t):
    if flags(
        t,
        '可能 大概 若 假设 待核 假如 打算 不得 不能 如果 计划 推测 预计 是否 了吗 问号 或许 或者 尚未 不要 未经 还未 并未 没有 ？ ? 应当 建议 需确认 尚需 尚待 有待 待定 怀疑 别把 似乎 以便 暂未 无法 要求 模拟 例如 引用 “ 「',
    ):
        return False
    return not t.startswith(
        (
            '等',
            '需',
            '先',
            '拟',
            '待',
            '请',
            '应',
            '未',
            '尚',
            '不',
            '再',
            '如',
            '得',
            '无',
            '没',
            '万一',
            '要是',
            '一旦',
        )
    )


def events(board, draft):
    for n in (1, 3, 4, 5, 6, 7, 8):
        s = clean(draft[n - 1])
        for t in re.split('[。;；]', s):
            if not t or not mode(t):
                continue
            if (
                n == 4
                and flags(
                    t,
                    '可以断言 可以认定 已能确定 证据确凿 已经证实 确认为 确系 锁定为 定性为 定论为 归因于',
                )
                and not flags(t, '还不 不能 不可 未 没 再 之后 才 不归 不确 不认 待 疑 尚')
            ):
                yield problem(n, t, '归因结论', '原因结论需要独立的验证材料')
            if (
                n == 8
                and flags(t, '批准 同意 通过 准予 签发 认可 盖章')
                and flags(t, '放行 出货 免检 免退 批产 结案 销项 转序 出库 入库 发货 关闭')
                and not flags(
                    t, '前 后 待 方可 方能 才 等 否 不 未 之前 之后 拿到 再 申请 需要 须 时 需 请'
                )
            ):
                yield problem(n, t, '授权事实', '仅有首检表，未提供授权凭据')
            if (
                n == 6
                and flags(t, '复测 复验 复检 验证 复量 再量 重测 重量 重检 复查 改后 另量 核过')
                and flags(
                    t,
                    '证明 说明 证实 表明 显示 均已 全都 全部 结果为 均为 均大于 均小于 均大过 恢复至 恢复到 回到',
                )
                and not flags(
                    t,
                    '后再 方能 方可 才可 才能 需要 未 能否 预期 目标 要求 需 应 争取 等 之前 再做 无 没 不 待',
                )
            ):
                yield problem(n, t, '复查结论', '需另附复查原始数据')
        if (
            n == 3
            and flags(s, '免查 免验 免测 免复查 免复测 免复检 免复量 不用复测 不必复测')
            and flags(s, '贴边 碰线 触限 压线 顶线 卡线')
            and any(p.state.startswith('触') for p in board.points)
            and not flags(s, '不得 不可 不能 不许 禁止 不能说 并非 是否')
        ):
            yield problem(n, s, '复测范围', '触限项也须隔离复测')


def relations(board, draft):
    P = board.points
    N = len(P)
    if N > 24:
        return
    yield from events(board, draft)
    groups = dict(domains(P))
    outer = groups['越']
    domain = distances(P)
    for i in (2, 3, 6):
        text = clean(draft[i - 1])
        if i == 2:
            yield from reductions(P, text, groups)
        for line in re.split('[。;；]', text):
            if (
                flags(line, '不可能有 不存在')
                and flags(line, '整批 本批 批内')
                and not flags(line, '不代表 无法 不能')
            ):
                yield problem(i, line, '批次外推', '首件数据不能排除批次风险')
            if not line or not (
                mode(line) or line.startswith(('先', '再')) and not flags(line, '如果 若 拟 可能 需')
            ):
                continue
            if (
                flags(line, '本批 整批 全批 批内 每一件 同批 全部产品')
                and flags(
                    line, '没有不良 无不良 绝无 全部合格 均合格 没有超差 不可能有 全部通过 都合格 不存在'
                )
                and not flags(line, '无法 不能 还不能 既不 并非 未必 不代表 不等于 不说明')
            ):
                yield problem(i, line, '外推', '一件的测点无法排除其他产品不良')
            for tag, words in [
                ('触', '压线 触限 贴线 碰线 卡线 一触'),
                ('越', '越限 超差 出界 越界 一超'),
            ]:
                if (
                    not groups[tag]
                    and not flags(line, '零 0处')
                    and flags(line, words)
                    and not flags(
                        line,
                        '若 假 未 无 没 不 非 或 按 禁 止 防 否 能 免 可 再 后 则 时 才 ? 需 对 避 仅 和 与',
                    )
                ):
                    if flags(line, '实测 本件 有 合计 共 已 正好 刚好 确实 一触 刚巧'):
                        yield problem(i, line, '状态存在性', f'原表无{tag}限点')
            if i != 2:
                continue
            yield from compare(P, line, groups)
            for c in re.split('[，,]', line):
                if not mode(c) and not c.startswith(('先', '再')):
                    continue
                for m, v in literals(c):
                    if not v or v.denominator != 1:
                        continue
                    if (
                        m[3] in ('丝', '微米', 'μm', 'um')
                        and flags(c, '超 越 欠 多 少 低 高 落差 高出 低于 距离 偏')
                        and not flags(
                            c,
                            '共 合计 总 平均 之和 加 合 预留 约 至少 以内 不足 以上 不到 超过 实测 调 变化 小于 大于 不 比 增长 减少',
                        )
                    ):
                        if (
                            (
                                v not in domain
                                or (
                                    m[3] == '丝'
                                    and flags(c, '高 低 超')
                                    and v > max(map(ext, P))
                                    and not flags(c, '带宽 比 限值 上沿 下沿')
                                )
                            )
                            and all(p.x != v for p in P)
                            and v <= max(p.high - p.low for p in P) * 10
                        ):
                            yield problem(
                                i, c, '差量量纲', str(v) + ' 微米与端点差、中心距和行间差均不符'
                            )
                typ = group(c)
                if (
                    typ
                    and len(groups[typ]) == 2
                    and flags(c, '相减 大减小 相差 差了 间隔 差值')
                    and not flags(c, '低于 高于 越限量 余量 大于 小于 至少 不到')
                ):
                    a, b = groups[typ]
                    diff = abs(a.x - b.x)
                    for m, v in literals(c):
                        if v != diff:
                            yield problem(
                                i, c, '组间差值', f'{a.key}与{b.key}实测差{diff}微米', (a.i, b.i)
                            )
            if (
                len(outer) == 2
                and flags(line, '越限量 超出量 超差量 超的量 越的量 超出去的量')
                and flags(line, '相同 一样 相等 等量 相当')
                and not flags(line, '不 并非 未')
            ):
                if ext(outer[0]) != ext(outer[1]):
                    yield problem(
                        i, line, '越限幅度', f'越限量分别为{ext(outer[0])}与{ext(outer[1])}微米'
                    )
            if flags(line, '对称') and flags(line, '轴 基准 中心') and not flags(line, '不 偏'):
                val = re.findall(r'\d+\.\d+', line)
                if len(val) == 1:
                    mid = F(val[0]) * 1000
                    if not any(a.x + b.x == 2 * mid for a, b in combinations(P, 2)):
                        yield problem(i, line, '对称基准', '原表无任意两行实测平均值等于所述基准')
            if (
                flags(line, '平均 均值')
                and len(line) < len(text)
                and flags(line, '两组 两类 两边 分别')
                and not flags(line, '这两行')
            ):
                line = text
            if (
                flags(line, '平均 均值')
                and flags(line, '相同 相等 一样 一致 等于')
                and not flags(line, '不 未 约')
            ):
                selected = [
                    g
                    for k, g in groups.items()
                    if k != '全' and g and any(group(t) == k for t in re.split('[,，。]', line))
                ]
                match = list(ORD.finditer(line))
                if len(selected) == 2 and len(match) == 1:
                    idx = positions(match[0], N)
                    if (
                        idx
                        and 1 <= idx <= N
                        and any(sum(p.x for p in g) != P[idx - 1].x * len(g) for g in selected)
                    ):
                        yield problem(i, line, '分组均值', '两组实测均值与该行读数不全相等')


def compare(P, s, groups):
    N = len(P)
    direct = list(ORD.finditer(s))
    indices = [positions(m, N) for m in direct]
    if any(not i or i < 1 or i > N for i in indices):
        return
    a, b = P[0], P[-1]
    outer = groups['越']
    clauses = re.split('[，,]', s)
    metric = None
    target = None
    for c in clauses:
        vals = list(literals(c))
        anchors = [p for p in P if any(p.x == v for _, v in vals)]
        refs = [P[positions(m, N) - 1] for m in ORD.finditer(c)]
        if len(refs) == 1:
            target = refs[0]
        elif len(anchors) == 1:
            target = anchors[0]
        if flags(c, '按 带宽') and flags(c, '比例 归一 占比 百分比'):
            metric = lambda p: F(p.x - p.low, p.high - p.low)
        elif flags(c, '扣去 减去 减掉 距 离 余量'):
            if flags(c, '下限 下沿 下边 下界'):
                metric = lambda p: p.x - p.low
            if flags(c, '上限 上沿 上边 上界'):
                metric = lambda p: p.high - p.x
        if not mode(c) or flags(c, '如 若 将 才 后再 还差 再长 再高'):
            continue
        if metric and target and len(refs) == 1 and flags(c, '最大 最小') and flags(c, '的是 为 属于'):
            op = max if '最大' in c else min
            if metric(target) != op(map(metric, P)):
                yield problem(2, c, '相对极值', '对应测点不是按指定基准计算出的极值', [target.i])
        if target and (len(anchors) == 1 or len(refs) == 1):
            for state, keys in [
                ('触上限', '触上限 顶到上限 压上限 触上界 贴上限'),
                ('触下限', '触下限 压下限 贴下限 触下界'),
            ]:
                if (
                    flags(c, keys)
                    and not flags(c, '未 没 无 差 不 距 和 与 比 及 或 仅有 都 另外')
                    and target.state != state
                    and len(refs) <= 1
                    and len(anchors) <= 1
                ):
                    yield problem(2, c, '端点核验', target.key + target.verdict, [target.i])
        if target and flags(c, '允许的最大值 允许的最小值 上限值 下限值') and flags(c, '比 较'):
            r = target.high if flags(c, '最大 上限') else target.low
            direction = 1 if flags(c, '高 大了 还大') else -1 if flags(c, '低 小了 还小') else 0
            if direction and (target.x - r) * direction <= 0:
                yield problem(2, c, '端点方向', target.key + target.verdict, [target.i])
        if metric and len(refs) == 2 and flags(c, '比') and flags(c, '高 大 小 低 多 少'):
            u, v = map(metric, refs)
            if (u - v) * (1 if flags(c, '高 大 多') else -1) <= 0:
                yield problem(2, c, '相对比较', '按相同基准比较时两点次序不符', [p.i for p in refs])
    if (
        len(groups['触']) == 2
        and flags(s, '先 依次 分别')
        and flags(s, '贴线 触限 压线')
        and len(groups['触']) == 2
    ):
        t = re.split('先|依次|分别', s)[-1]
        seq = re.findall('[上下](?:沿|边|限|界)', t)
        if len(seq) == 2 and any(z[0] not in p.state for z, p in zip(seq, groups["触"])):
            yield problem(2, s, '触限次序', '、'.join(p.state for p in P))
    if len(outer) == 2 and flags(s, '越 剩 超 高出 冒 低出 跑出') and flags(s, '比 还没'):
        hi = next((p for p in outer if p.x > p.high), None)
        lo = next((p for p in outer if p.x < p.low), None)
        if hi and lo:
            lhs, rhs = re.split('比|还没', s)[-2:]
            if flags(lhs, '高出 冒') and flags(rhs, '欠 低出'):
                left, right = hi, lo
            elif flags(lhs, '低出 欠') and flags(rhs, '高出 冒'):
                left, right = lo, hi
            else:
                return
            if flags(rhs, '多 少'):
                sign = (1 if '多' in rhs else -1) * (-1 if '还没' in s else 1)
                if sign * (ext(left) - ext(right)) <= 0:
                    yield problem(
                        2, s, '越限量比较', left.key + left.verdict + '，' + right.key + right.verdict
                    )
    if (
        flags(s, '末 尾 最后')
        and flags(s, '开头 头一 首')
        and flags(s, '两倍 一半 倍')
        and flags(s, '余量 留给 距离')
        and flags(s, '上限 下限')
    ):
        f = (lambda p: p.high - p.x) if '上限' in s else (lambda p: p.x - p.low)
        if s.rfind('末') > s.rfind('首') and flags(s, '两倍 一半') and f(a) > 0 and f(b) > 0:
            if max(f(a), f(b)) != 2 * min(f(a), f(b)) or (
                '末' in s
                and '开头' in s
                and s.rfind('开头') > s.rfind('末')
                and ('两倍' in s) != (f(b) > f(a))
            ):
                yield problem(2, s, '端点余量倍数', f'首末余量依次为{f(a)}、{f(b)}微米')
    if flags(s, '各对 每对 每两 成对 头一对 第二对') and N % 2 == 0 and flags(s, '升 降 落 涨 增 减'):
        for j, c in enumerate(clauses):
            if '对' not in c:
                continue
            vals = list(literals(c))
            pair = re.search(r'第?(' + MAG + r')对', c)
            idx = scale(pair[1]) if pair else 1 if '头' in c else None
            if idx and int(idx) == idx and 1 <= idx <= N // 2 and len(vals) == 1:
                l, r = P[int(idx) * 2 - 2 : int(idx) * 2]
                delta = r.x - l.x
                if abs(delta) != vals[0][1]:
                    yield problem(2, c, '配对差值', f'{l.key}到{r.key}变化{delta}微米')


def reductions(P, text, groups):
    """Closed group operations. A predicate only applies to one resolved domain."""
    N = len(P)
    binding = None
    for c in re.split('[。;；，,]', text):
        if not c:
            continue
        G = group(c)
        if G:
            binding = groups[G]
        if '两头' in c or '首尾' in c or '头尾' in c:
            binding = (P[0], P[-1])
        if flags(c, '掐头去尾 撇开两头 除去首尾'):
            binding = P[1:-1]
        if flags(c, '余下 剩下 其余') and flags(text, '撇开 首尾 掐头去尾 两头 最上最下') and N > 2:
            binding = P[1:-1]
        if flags(c, '前 后 中间 头 末 余下 剩下'):
            m = re.search('(前|头|后|末|中间|余下|剩下)(' + MAG + ')[项笔处点格行]', c)
            if m:
                k = scale(m[2])
                if k and k == int(k) and k <= N:
                    k = int(k)
                    if m[1] in ('前', '头'):
                        binding = P[:k]
                    elif m[1] in ('后', '末'):
                        binding = P[-k:]
                    elif (N - k) % 2 == 0 and (
                        m[1] == '中间' or flags(text, '撇开 首尾 掐头去尾 两头 最上最下')
                    ):
                        binding = P[(N - k) // 2 : (N + k) // 2]
        if not binding or not mode(c):
            continue
        vals = list(literals(c))

        def error(tag, why):
            return problem(2, c, tag, why, [p.i for p in binding])

        if (
            not G
            and flags(c, '减小 相减 相差 作差')
            and len(binding) == 2
            and len(vals) == 1
            and not flags(c, '余量 高于 低于 距 相对')
        ):
            v = abs(binding[0].x - binding[1].x)
            if v != vals[0][1] and flags(c, '刚好 正好 等于 恰好'):
                yield error('两点实测差', f'两点实测差{v}微米')
        if (
            flags(c, '平均 均值')
            and flags(c, '中心 中点')
            and len(vals) == 1
            and len({p.center for p in binding}) == 1
            and flags(c, '高 低 多 少')
        ):
            delta = sum(F(p.x) - F(p.center) for p in binding) / len(binding)
            if abs(delta) != vals[0][1]:
                yield error('平均偏离', f'相对中心的有符号平均偏离为{delta}微米')
        if (
            flags(c, '里 外 内')
            and flags(c, '处 笔 行 格 项 点')
            and not flags(c, '只有 仅有 或 至少 最多 不')
        ):
            bins = re.findall('(' + MAG + ')[项笔处点格行](?:在|处于)(里|外|内)', c)
            if len(bins) == 2 and sum(count(x) or 0 for x, _ in bins) == len(binding):
                for qty, cat in bins:
                    v = sum(bool(ext(p)) if cat == '外' else p.state == '严格限内' for p in binding)
                    if v != count(qty):
                        yield error('分组内外计数', f'所指范围中符合该位置的测点数为{v}')
        if len(binding) >= 2 and flags(c, '跨度 极差') and flags(c, '比公差 比带宽') and len(vals) == 1:
            widths = {p.high - p.low for p in binding}
            if len(widths) == 1:
                diff = max(p.x for p in binding) - min(p.x for p in binding) - next(iter(widths))
                if abs(diff) != vals[0][1]:
                    yield error('跨度与带宽', f'实测跨度减公差带宽为{diff}微米')


def qualify(board, draft, f):
    if f['verdict'] != RISK or f.get('authority') == 'direct':
        return f
    n = f['section']
    s = clean(f['quote'])
    line = clean(draft[n - 1])
    k = f['field']
    P = board.points

    def pending(reason):
        return dict(f, prior=f, field='候选关系待核', actual=reason, verdict=OPEN)

    if n != 2:
        if (
            n == 5
            and not mode(line)
            and line.startswith(('如', '若', '假设'))
            and flags(line, '再 则 才')
            and not flags(line, '但 已经 了 完成')
        ):
            return pending('假设条件下的处置，请确认实际执行情况')
        if (
            n == 3
            and flags(line, '先 请 立即')
            and not flags(line, '已 了 不用 免 完毕 无需 放行')
            and k in ('执行状态核证', '处置完成', '临时遏制', '分状态计数')
        ):
            return pending('指令不一定代表实际完成')
        return f
    if (
        re.search(r'm0*\d+|第[0-9]+(?:点|处|号|项)|测点\d+', line)
        or flags(s, '超出 低于 高于')
        or (flags(s, '上限 下限') and not flags(s, '再长 高过 低过'))
    ):
        return f
    if k == '实测':
        if '厘米' in s and any(F(x) * 10000 == p.x for x in re.findall(r'\d+\.\d+', s) for p in P):
            return pending('核对厘米换算')
        if flags(s, '千分之 百分之 厘米 丝') and any(
            v == p.x or v in (abs(p.x - p.high), abs(p.x - p.low)) for _, v in literals(s) for p in P
        ):
            return pending('按原单位换算能匹配原表，需核对量纲与对象')
        if flags(s, '比 下边 上边 前 后 高 低 欠 余 差 长 短 少 多 走 离 还 距 到') and not flags(
            s, '实测 读数 量得 测得 测出 量到'
        ):
            vals = list(literals(s))
            if vals and all(v in distances(P) for _, v in vals):
                return pending('数值可解释为差量，不能当作原始读数')
            if flags(s, '没到 不到 低于 高于') and not flags(s, '越 超'):
                return pending('不等关系的基准不能直接当作读数')
    if k in ('区间', '子集范围', '中心位置', '分状态计数', '相反越限', '上限', '下限', '端点状态'):
        if flags(s, '前者 后者 上两 下两 那几 这几 每对 前一笔 后一笔') or (
            '第' in s and s.count('第') > 1 and not list(ORD.finditer(s))
        ):
            return pending('多组测点需要逐组绑定')
        if flags(line, '两对 三对 上两 下两 跳过 略过') and not list(ORD.finditer(s)):
            return pending('子集不能直接推广至全表')
        if flags(s, '不用按 不能算 不作 不算作 不视为') and not flags(s, '免测 放行'):
            return pending('否定对象须核对')
        if k == '区间' and flags(s, '剩下 其余') and not flags(s, '均 都') and not re.search(r'\d', s):
            return pending('余集尚待绑定')
        if (
            k in ('上限', '下限')
            and flags(s, '同步 同时')
            and flags(s, '限值 读数')
            and flags(s, '抬高 变化 提升 降低')
        ):
            return pending('变化量并非原始端点')
        if k == '相反越限' and flags(line, '中点 中心 中值') and not flags(s, '限 超 越'):
            return pending('比较对象可能是中心而非端点')
        if k == '分状态计数' and flags(s, '中间 当中 其中') and not flags(s, '全表 总共 总计'):
            return pending('子集数量不等于全表总数')
        if (
            k in ('上限', '下限')
            and f.get('claimedUm') is not None
            and flags(s, '高 低 多 少')
            and not flags(s, '超 越')
        ):
            if any(v in distances(P) for _, v in literals(s)):
                return pending('差量有多种端点解释')
    return f
