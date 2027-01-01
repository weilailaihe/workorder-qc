"""Type-bound numerical witnesses for unambiguous assertions only.

A valid witness names a source domain, a reduction, rows, an exact expected
value from the draft and an exact observed value from the table. No matching
by loose scalar equality. Unsupported structures fall through unchanged.
"""

from dataclasses import dataclass
from fractions import Fraction as F
import re
from language12 import clean, count
from scope14 import flags, ORD, positions
from matrix14 import ext, literals, UNIT, scale, MAG
from certificates14 import proof


@dataclass(frozen=True)
class Witness:
    phrase: str
    kind: str
    points: tuple
    expected: F
    observed: F
    unit: str = '微米'

    def matches(self):
        return self.expected == self.observed

    def evidence(self):
        return {
            'fragment': self.phrase,
            'operation': self.kind,
            'rows': [x.i for x in self.points],
            'draft': str(self.expected),
            'actual': str(self.observed),
            'unit': self.unit,
            'match': self.matches(),
        }

    def explain(self):
        return (
            '、'.join(p.key for p in self.points)
            + ' · '
            + self.kind
            + ' = '
            + str(self.observed)
            + self.unit
            + '，原句为'
            + str(self.expected)
            + self.unit
        )


def simple_number(clause):
    tokens = list(literals(clause))
    if len(tokens) > 1:
        (a, x), (b, y) = tokens[:2]
        if (
            len(tokens) == 2
            and a[3] == '丝'
            and b[3] in ('微米', 'um', 'μm')
            and clause[a.end() : b.start()] in ('又', '零', '')
            and y < 10
        ):
            return a.start(), b.end(), F(x) + F(y)
        return None
    if tokens:
        m, x = tokens[0]
        if m.start() and clause[m.start() - 1] in '负+-.0123456789百千万/之':
            return None
        return m.start(), m.end(), F(x)
    m = list(re.finditer(r'(?<![0-9.+\-])\d{1,6}\.\d{1,6}(?!\d)', clause))
    if len(m) == 1:
        unit = [v for k, v in UNIT.items() if k in clause[: m[0].start()]]
        if flags(clause, '英寸 英尺 道 忽 米制 厘米值 丝米 纳米 百分之一 指示 格数 比例 倍数'):
            return None
        return m[0].start(), m[0].end(), F(m[0][0]) * (unit[-1] if unit else 1000)
    return None


def select(s, P):
    """Accept a single explicit domain. Refuse overlapping domains."""
    if flags(
        s,
        '倒着 反着 重排 排序 排第 组内 最大的 最小的 各组 每对 每组 本组 前一个 后一个 前一点 后一点 下一 上一 同一 同组 其余 另外 别的 前面 后面',
    ):
        return ()
    m = re.match(r'^第([一二三四五六七八1-8])(?=比|读数|实测|量得|高于|低于|超出|距离|距)', s)
    if m and '第' not in s[m.end() :] and 'm0' not in s:
        k = count(m[1])
        return (P[k - 1],) if k <= len(P) else ()
    refs = list(ORD.finditer(s))
    if refs and (
        flags(s, '它 其中 两组 这一组 另一组 另外的 这几项 相邻')
        or (
            len(refs) == 1
            and re.search(r'第?[一二三四五六1-6](?:和|与|、|跟|及)第?[一二三四五六1-6]', s)
        )
    ):
        return ()
    if refs:
        idx = [positions(x, len(P)) for x in refs]
        if not all(k and 0 < k <= len(P) for k in idx) or len(set(idx)) != len(idx):
            return ()
        if flags(s, '各自 以及另外 前两 后两 首尾 头尾') or (
            len(idx) > 1 and flags(s, '到第 至第 到m 至m')
        ):
            return ()
        return tuple(P[k - 1] for k in idx)
    pair = re.search(
        r'第?([一二三四五六1-6])(?:和|与|、|跟|及)第?([一二三四五六1-6])(?:个)?(?:号|格|笔|行|项|处|点)',
        s,
    )
    if pair:
        a, b = map(count, pair.groups())
        if a != b and max(a, b) <= len(P):
            return P[a - 1], P[b - 1]
        return ()
    prefix = list(
        re.finditer(r'(前|头|后|末)([一二两三四五六七八1-8])个?(?:测点|项|点|行|笔|处|格|档)', s)
    )
    if prefix:
        if len(prefix) != 1:
            return ()
        x = prefix[0]
        k = count(x[2])
        if k <= len(P):
            return P[:k] if x[1] in '前头' else P[-k:]
        return ()
    if flags(s, '首尾 头尾 首末') and len(P) > 1:
        return P[0], P[-1]
    if flags(s, '全表 所有测点 各点实测 全部实测 全部测点 整张表') and not flags(s, '其中 除 排除'):
        return P
    return ()


def signed_op(prefix):
    high = flags(prefix, '多 高 大 超 上偏 正偏 高出 往上')
    low = flags(prefix, '少 低 小 不足 下偏 负偏 欠 往下')
    if high == low:
        return None
    return 1 if high else -1


def single(p, s):
    center = flags(s, '中值 中心 中点 正中 中央')
    low = flags(s, '下限 下界 下边线 下沿 下端点')
    high = flags(s, '上限 上界 上边线 上沿 上端点')
    if sum((center, low, high)) > 1:
        return
    if flags(
        s,
        '每对 前一 后一 本组 抽了 误录 抄为 先量 再读 偏离 偏差 已经偏 实测差值 相对百分 还差 回到 差距',
    ) or ('比' in s and flags(s, '它 同一 前一 上一 另一 剩余')):
        return
    if not (center or low or high):
        if flags(s, '越限量 超出量 超差量 越界量'):
            return '越限量', ext(p)
        if flags(s, '公差带宽 公差宽度'):
            return '公差带宽', p.high - p.low
        if (
            flags(s, '实测 测得 量得 读数 量出 测量值')
            or (
                s.endswith(('是', '为'))
                and list(ORD.finditer(s))
                and len(s) <= 6
                and not flags(s, '序号 代码 标准 同样 也 同为 仍 都 一样 还是 相同 前者 后者 同是 各 又')
            )
        ) and not flags(s, '偏 差 多 高 大 少 低 小 端 余 超 离 之外 不足 达 比 距 增 减 极值'):
            return '实测', p.x
        return
    anchor = '中心' if center else '下限' if low else '上限'
    v = F(p.center if center else p.low if low else p.high)
    if flags(s, '距离 距 离') and not flags(
        s, '比 再 还有 差了 外侧 内侧 越 以内 以外 高 低 少 多 大 小'
    ):
        return '实测与' + anchor + '的绝对距离', abs(p.x - v)
    sign = signed_op(s)
    if (
        sign
        and not flags(s, '允许 最大 最小')
        and flags(s, '比 高于 低于 超过 超出 超上 高出 低出 不足 高过 低过')
    ):
        return ('实测减' + anchor if sign == 1 else anchor + '减实测'), sign * (p.x - v)
    if flags(s, '为 等于 是') and not flags(s, '实测 差 偏 量 高 低 过 还 余 少 多 大 小 到 比 出 读'):
        return anchor, v
    return


def reduce_group(P, s):
    x = tuple(F(p.x) for p in P)
    if flags(
        s,
        '公差带宽 之和差 成对 各自 先后 分别 相邻 每次 间隔 均为 同时 依次 分组 每一 逐个 端点差 排列 顺序 之比',
    ):
        return
    av = flags(s, '均值 平均 均数')
    span = flags(s, '极差 相差 相隔 之差 相距 差值')
    total = flags(s, '相加 总和 合计 之和')
    if sum((av, span, total)) > 1:
        return
    if flags(s, '越限量 超差量 超出量') and total:
        if not flags(s, '比 多 少 高 低 大 小'):
            return '越限量合计', sum(map(ext, P))
        return
    if flags(
        s,
        '公差 上限 下限 中心 中点 偏 余 越限 触限 超差 边界 外 超出 越界 端点 超上 过线 贴线 出界 宽 离 距离',
    ):
        return
    if len(P) == 2 and '比' in s and not (av or span or total) and len(list(ORD.finditer(s))) == 2:
        sign = signed_op(s)
        if sign and not flags(s, '绝对 位置 次数 平均 倍'):
            return '前述减后述' if sign == 1 else '后述减前述', sign * (x[0] - x[1])
        return
    if flags(s, '它 比 多 少 还 高 低 大 小 差了 另 加上 减去 增 减 里面'):
        return
    if av:
        return '实测均值', sum(x) / len(x)
    if total:
        return '实测合计', sum(x)
    if span and (len(x) == 2 or '极差' in s):
        return '实测极差', max(x) - min(x)
    return


def eligible(t):
    return not flags(
        t,
        '请勿 别把 不许 请 禁止 勿写 不能 不要 不是 不得 不该 不应 没有 能说 写成 写作 抄成 错把 引用 引号 以为 记成 若 假如 如果 预计 假设 可能 或者 估计 大致 大约 约 略 上下 左右 范围 至少 至多 最多 不超过 不低于 超过了才 小于 大于 才会 不一定 应为 目标 建议 待 复量 复测 重测 再量 抽检 检具 量具 仪器 误差 精度 问题 加工 调整 后来 不是 不等于 不比 未 没 非 并不 尚不 不足以 被写成 写错 但 其实 纠正 正确的 误写 ? “ ” " / 或 可能 分别 曾 吗 并非 实测减 去掉 以外 除 按照 必须 仅供 加上 减去 补偿 再多 再少 最好 能否 是否 既然 比如 例如 原先 之前 改成 变成 调到 改为',
    )


def inspect(board, text):
    if len(board.points) > 8:
        return
    for sentence in re.split('[。;!?\\n]', clean(text)):
        if not sentence or not eligible(sentence):
            continue
        for s in sentence.split(','):
            num = simple_number(s)
            if not num:
                continue
            a, end, y = num
            if s[end:].strip('了整正.') or flags(
                s, '再算 重算 不合格 不含 原本 如果 之前 昨日 连续 每次 过一遍 误差'
            ):
                continue
            head = s[:a]
            if re.search(r'(?:毫米|微米|mm|um|丝|[.]\d+|负|\+|-|~)', head):
                continue
            pts = select(head, board.points)
            if not pts:
                continue
            op = single(pts[0], head) if len(pts) == 1 else reduce_group(pts, head)
            if op:
                kind, v = op
                yield Witness(s, kind, pts, y, F(v))


def conflicts(b, draft):
    for w in inspect(b, draft[1]):
        if not w.matches():
            yield proof(2, w.phrase, '带单位的关系式', w.explain(), w.points)


# Quantified statements use explicit scopes; no inference by number lookup.
from collections import defaultdict


def partitions(P):
    yield '全表', P
    for name, op in (
        ('越限', lambda p: ext(p) > 0),
        ('触限', lambda p: p.x in (p.low, p.high)),
        ('限内', lambda p: p.low < p.x < p.high),
        ('需复测', lambda p: not p.low < p.x < p.high),
        ('超上', lambda p: p.x > p.high),
        ('超下', lambda p: p.x < p.low),
        ('奇数', lambda p: p.i % 2 == 1),
        ('偶数', lambda p: p.i % 2 == 0),
    ):
        yield name, tuple(p for p in P if op(p))
    if len(P) % 2 == 0:
        yield '前半', P[: len(P) // 2]
        yield '后半', P[len(P) // 2 :]
    if len(P) > 2:
        yield '首尾', (P[0], P[-1])
        yield '中间', P[1:-1]


def span(q):
    return max(q) - min(q)


def avg(q):
    return sum(q, F(0)) / len(q)


def profile(P):
    return {
        '实测': [F(p.x) for p in P],
        '越限量': [F(ext(p)) for p in P],
        '下端差': [F(p.x - p.low) for p in P],
        '上端差': [F(p.high - p.x) for p in P],
        '距中心': [abs(F(p.x) - F(p.center)) for p in P],
        '中心偏差': [F(p.x) - F(p.center) for p in P],
        '距近端': [min(abs(p.x - p.low), abs(p.high - p.x)) for p in P],
        '带宽': [F(p.high - p.low) for p in P],
        '相对位置': [F(p.x - p.low, p.high - p.low) for p in P],
    }


def context(b, s, budget=475):
    """A prompt-side worksheet: independent of matches, verdicts and truth labels."""
    P = b.points
    if not 2 <= len(P) <= 8:
        return ''
    lines = []

    def emit(label, vs):
        text = label + ' ' + '，'.join(map(str, vs))
        if sum(map(len, lines)) + len(text) < budget:
            lines.append(text)

    features = profile(P)
    for k, terms in [
        ('下端差', '下限 下端 小端 底部 下沿 下边 下杠 到底 下余量'),
        ('上端差', '上端 上限 大端 顶部 上沿 上边 上杠 到顶 上余量'),
        ('距中心', '中心 中点 中值 中央'),
        ('距近端', '离边 最近 近端 近边 离两端 近线'),
        ('相对位置', '比例 成 百分之 所占 位置 几分 占 分之'),
        ('越限量', '过线 越限 超差 超限 冒出 超出量'),
    ]:
        if flags(s, terms):
            emit(
                {
                    '下端差': '实测减下限',
                    '上端差': '上限减实测',
                    '相对位置': '实测减下限再除以带宽(无量纲)',
                }.get(k, k),
                features[k],
            )
    if flags(s, '相邻 连着 每次 每行 每档 等差 依次 逐 递 从前往后 往后 顺着'):
        for k in ('实测', '下端差', '上端差', '中心偏差'):
            val = features[k]
            emit(k + '后减前', [y - x for x, y in zip(val, val[1:])])
    pairs = flags(
        s,
        '一对 两对 三对 每对 分组 两组 配对 两两 头尾 首尾 两半 前半 后半 前两 后两 前俩 后俩 前三 后三 头两 成对 中间两 末两',
    )
    if pairs and len(P) >= 4:
        sets = list(partitions(P))
        for j in range(0, len(P) - 1, 2):
            sets.append(('顺序对', P[j : j + 2]))
        seen = set()
        for key, group in sets:
            if (
                len(group) < 2
                or group in seen
                or len(group) == len(P)
                or key in ('越限', '限内', '触限', '需复测', '超上', '超下')
            ):
                continue
            if key in ('奇数', '偶数') and not flags(s, '单号 双号 奇数 偶数'):
                continue
            seen.add(group)
            x = [p.x for p in group]
            emit(
                key + '行' + ','.join(str(p.i) for p in group),
                ['均值' + str(avg(x)), '极差' + str(span(x)), '和' + str(sum(x))],
            )
    if flags(s, '极值 最高 最大 最小 最低 最远 最近 余者 去掉 排除'):
        x = sorted(b.x)
        emit('最小最大两实测', ['均值' + str(avg([x[0], x[-1]])), '差' + str(span(x))])
        if len(x) >= 3:
            emit('去掉一个实测极值后的均值', ['去最小' + str(avg(x[1:])), '去最大' + str(avg(x[:-1]))])
    return (
        (
            '\n程序附表（单位微米，分数为精确值，未标行号的列表按原表顺序，按原文自行选取对应范围）\n'
            + '\n'.join(lines)
        )
        if lines
        else ''
    )


QWORD = r'(?:个)?(?:测点|项|处|点|行|笔|格|号|档)'
DOMAINS = {
    '越限': '越限 超差 超限 出界 越界',
    '触限': '触限 贴线 到边 压线',
    '限内': '严格限内 严格在内 限内 带内',
    '需复测': '必须复测 应当复测 必须重测 需要复测 要隔离复测',
    '超上': '越上限 超上限 高于上限',
    '超下': '越下限 低于下限',
    '奇数': '奇数行 单号',
    '偶数': '偶数行 双号',
    '前半': '前半 上半',
    '后半': '后半 下半',
}


def defined(s, P):
    names = [name for name, terms in DOMAINS.items() if flags(s, terms)]
    if len(names) == 1:
        return names[0], dict(partitions(P))[names[0]]
    return '', ()


def quantities(b, text):
    P = b.points
    if not 2 <= len(P) <= 8:
        return
    for sent in re.split('[。;!?\\n]', clean(text)):
        if not eligible(sent) or flags(
            sent,
            '只有其中 其余 余下 另 除 其一 还是 分组 先后 那些 一共分 前一 后一 重复 其他 原来 变化 不 仅看 单看 只看 只算 只取 排序 差不多 一次 二次 排掉 挑 选 任选 取样 抽 例子 预计 多于 少于 至少 多出 里边 之中 不足 需要再',
        ):
            continue
        previous = ''
        for c in sent.split(','):
            if not c:
                continue
            phrase = c
            name, domain = defined(c, P)
            if name and name not in ('前半', '后半', '奇数', '偶数'):
                # Use a complete cardinality assertion, not a partial mention of a subset.
                terms = DOMAINS[name].split()
                pat = '(?:' + '|'.join(terms) + ')'
                m = re.fullmatch(
                    r'(?:全表|这张表|首检)?(?:共|一共|总共)?(?:有)?('
                    + MAG
                    + ')'
                    + QWORD
                    + r'(?:严格|是|在|属|属于)?'
                    + pat
                    + r'(?:的)?',
                    c,
                )
                if not m:
                    m = re.fullmatch(
                        r'(?:全表|这张表|首检)?'
                        + pat
                        + r'(?:的|点|项|点位|的点|的测点)?(?:一共|总共|合计|共计|共有|有|共|只有|正好有|为|是|仅有|只占)('
                        + MAG
                        + ')'
                        + QWORD,
                        c,
                    )
                if m and count(m[1]) is not None and count(m[1]) <= len(P) + 1 and not previous:
                    yield Witness(c, name + '数量', P, F(count(m[1])), F(len(domain)), '处')
            previous = c
            if flags(
                c,
                '比 多于 少于 最大 最小 少了 高出 低于 高于 依次 增 递 还差 只差 先后 不足 之前 之后 倍 只算 先取 后取 减去 另 加上 贴线量',
            ):
                continue
            num = simple_number(c)
            if not num:
                continue
            a, e, x = num
            if c[e:].strip('了整.'):
                continue
            head = c[:a]
            if flags(head, '上限 下限 比 偏 各自 相邻 每组 余量'):
                continue
            name, domain = defined(head, P)
            if (
                not name
                or not domain
                or list(ORD.finditer(head))
                or flags(head, '首尾 前两 后两 第一 前三 后三 头两 两组 中间')
            ):
                continue
            if re.search(r'(?:[1-9一二三四五六两])' + QWORD, head):
                continue
            vals = [p.x for p in domain]
            if flags(head, '越限量 超差量 超出量 偏差 距离 公差带宽 绝对量'):
                continue
            ops = []
            if flags(head, '实测均值 实测平均 平均读数 平均实测'):
                ops.append(('实测均值', avg))
            if flags(head, '实测差 实测极差 读数相差 读数之差 读数差 实测相差 实测值相差'):
                ops.append(('实测极差', span))
            if flags(head, '实测总和 实测之和 实测合计 读数之和 读数相加'):
                ops.append(('实测合计', sum))
            if len(ops) != 1 or len(domain) < 2:
                continue
            label, op = ops[0]
            if op == span and len(vals) > 2 and '极差' not in head:
                continue
            yield Witness(c, name + '测点的' + label, domain, x, F(op(vals)))
