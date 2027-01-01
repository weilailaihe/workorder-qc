"""Read-only secondary verifier for scoped propositions.
Consumes only rows, draft and the previous decision. No evaluator labels or IDs.
"""

import re
from fractions import Fraction as F
from scope14 import flags, ORD, positions
from language12 import clean, count
from ledger14 import Ledger
from matrix14 import ext, MAG
from certificates14 import proof
from review12 import RISK, OPEN, summarize
from typed14 import select, simple_number, avg
from grounded14 import ordinal
from collections import defaultdict

UNITS = '量具 客诉 整批 样品 标准件 误写 例如 说法 反例 备注 举例 不是 不代表 并不 不算 并非 不是说 不应 不要 禁止 是否 是不是 有无 如果 假设 一旦 大概 估计 假如 条件 将来 将会 调整后 返修后 复测后 重测后 修改后 预计 新测 后续 计划用 未来 客户 倒序 从小到大 降序 升序 重排 由大到小 假定 假说 未必 不确定 可能 待确认 建议改成 原先拟 修改为 预测 问题在于 “ ? 吗'


def safe(s):
    return not flags(s, UNITS)


def operations(s):
    return re.split('[。;!?]', s)


def clauses(s):
    return [t for t in re.split('[。;,!?]', s) if t]


def mid(p):
    return F(p.center)


def required(p):
    return not p.low < p.x < p.high


def textref(c, P):
    p = ordinal(c, P)
    if p and len(list(ORD.finditer(c))) == 1:
        return p
    if c.startswith(('最后一', '末格', '末笔', '尾笔', '收尾')):
        return P[-1]
    if not c.startswith('第') and not re.match('^[一二三四五六七八1-8]号', c):
        return None
    m = re.match(
        r'^(?:第)?([一二三四五六七八1-8])(?:个|号|档|栏|笔|格|点|项|处|行|孔|个数|个测点|(?=超|低于|高于|正|贴|碰|触|到|越))',
        c,
    )
    if m:
        k = count(m[1])
        if k <= len(P):
            return P[k - 1]
    if c.startswith(('最末', '收尾', '最后', '末格', '尾项', '末笔', '尾笔', '最后面')):
        return P[-1]


def relation(name, c, pts, y, v, unit='微米'):
    return dict(
        operation=name,
        phrase=c,
        rows=[p.i for p in pts],
        actual=str(v),
        expected=str(y),
        match=y == v,
        unit=unit,
    )


def describe(a):
    return (
        '、'.join('M%02d' % i for i in a['rows'])
        + ' · '
        + a['operation']
        + '实为'
        + a['actual']
        + a['unit']
        + '，原文为'
        + a['expected']
        + a['unit']
    )


def directed(P, text):
    for sentence in operations(text):
        if not safe(sentence):
            continue
        for c in sentence.split(','):
            if not c or flags(
                c,
                '没 未 不 否 若 以后 改动 误 需 重做 怎么 之前 时再 新增 无 目标 至少 还需 偏差不大 完成后 只要 距离 相距 靠近 最近 最远 平均 允许量 先后 之差 其余 其他 除 外侧距离 上界内 下界内 多少 以上 以及 以下',
            ):
                continue
            p = textref(c, P)
            if p and not flags(
                c,
                '两个 两个数 两项 前两 后两 同时 和 与 极差 均值 合计 总和 平均 或者 及 各自 两者 区间内 昨天 复量为 复测为 试制 等分',
            ):
                if re.search(
                    r'(?:正好|恰好|刚好|正|恰|就在|原本在|位于|踩在|落在|处在)(?:位于|在|是|处于)?(?:本行|公差带|公差|带宽|自身|自己的)*(?:中值|中点|中心|正中|正中央|居中)(?:上|处|位置)?$',
                    c,
                ) and not flags(c, '调到 恢复 改为 附近 约 仅差'):
                    yield relation('相对中心偏差', c, [p], 0, F(p.x) - mid(p))
                if re.search(
                    r'(?:仍|还|也|严格|正好)?(?:在|为|属于|算|是|归|处在|落在)(?:严格|公差带)?(?:限内|开区间内|带内)$',
                    c,
                ) and not flags(c, '内侧 误差 偏差 说是 写为'):
                    yield relation('范围判定', c, [p], '严格限内', p.state, '')
                op = simple_number(c)
                if op:
                    i, j, y = op
                    if re.search(r'\d+\.\d+', c[:i]):
                        continue
                    tail = c[j:]
                    m = re.fullmatch(r'的(' + MAG + r')倍', tail)
                    if m and count(m[1]):
                        y *= count(m[1])
                    elif tail:
                        continue
                    head = c[:i]
                    k = re.search(
                        r'(超出|高出|超过|高于|低于|超|低过|高过)(上限|下限|上沿|下沿|上界|下界)(?:的量|幅度|量)?(?:为|是)?$',
                        head,
                    )
                    if k and not flags(
                        head, '前半 后半 最大 最小 还有 再次 倍数 之比 各 余量 绝对值 之前 之和'
                    ):
                        sign = (
                            -1
                            if k[1].startswith('低') or (k[1].startswith('超') and k[2].startswith('下'))
                            else 1
                        )
                        edge = p.low if k[2][0] == '下' else p.high
                        yield relation(
                            ('实测减' + k[2]) if sign > 0 else k[2] + '减实测',
                            c,
                            [p],
                            y,
                            sign * (p.x - edge),
                        )
            for name, expr, condition in [
                (
                    '触上限',
                    '(?:正好|正|刚好|恰好)?(?:碰|触|压|贴|顶|踩)(?:在|到|着)?(?:上限|上线|上沿|上边界)',
                    lambda p: p.x == p.high,
                ),
                (
                    '触下限',
                    '(?:正好|正|刚好|恰好)?(?:碰|触|压|贴|顶|踩)(?:在|到|着)?(?:下限|下线|下沿|下边界)',
                    lambda p: p.x == p.low,
                ),
                (
                    '越上限',
                    '(?:超过|高于|超出|越过|冲出|高出)(?:上限|上线|上沿|上边界)',
                    lambda p: p.x > p.high,
                ),
                (
                    '越下限',
                    '(?:低于|跌破|冲出|低过|低出)(?:下限|下线|下沿|下边界)',
                    lambda p: p.x < p.low,
                ),
            ]:
                m = re.search(
                    '(?<![第个0-9.])('
                    + MAG
                    + r')个?(?:处|项|行|笔|点|格|测点|档)(?:都|均|是|为|原本|实测)?'
                    + expr,
                    c,
                )
                if not m or flags(
                    c, '再取 复量时 假定 连续 新增 取样 备选 每次 按照 试着 轮 次 单独 其中的 待核查'
                ):
                    continue
                if m.start() and not flags(
                    c[: m.start()],
                    '个数 共有 总共 涉及 原表 本表 这 仅有 共计 还有 还有这 剩余 那 表上 首检 表中 其中 记录 里 有 另外 其余',
                ):
                    continue
                k = count(m[1])
                v = sum(map(condition, P))
                if k and k <= len(P) and k > v:
                    yield relation(name + '数量上界', c, P, k, v, '处')


def retest_split(P, draft):
    if len(P) % 2 or len(P) < 4:
        return
    k = len(P) // 2
    for n in (2, 3, 6):
        s = clean(draft[n - 1])
        pref = clean('。'.join(draft[:n]))
        if not safe(s) or flags(s, '不等 不同 未必 如果 其余 其他 后续 再次 不同组 复测后'):
            continue
        scopes = re.findall(
            r'(?:前后|首尾两组|上下两组)(?:组)?各(' + MAG + r')个?(?:测点|点|项|行|档|处|笔)', pref
        )
        if not scopes and not flags(pref, '前后两半 前后各半 前半与后半 前一半和后一半 前半后半'):
            continue
        if scopes and not all(count(x) == k for x in scopes):
            continue
        if flags(
            pref,
            '奇数 偶数 单号 双号 轮换 分别测 排序 同奇偶 中间组 交叉组 上限组 下限组 前后两批 甲乙组',
        ):
            continue
        for c in operations(s):
            if not flags(c, '两组 两半 两边 两拨 两份 前半 后半') or not flags(
                c, '一样多 相同 一样 相等 持平 各占一半'
            ):
                continue
            if (
                flags(c, '数目 数量 点数 项数 个数 笔数 处数 一样多')
                and flags(c, '必须 要 需 须 应')
                and flags(c, '复测 复量 复检 重测 复查 隔离')
            ):
                a = sum(map(required, P[:k]))
                b = sum(map(required, P[k:]))
                yield n, relation('按前后等分的必复测数量差', c, P, 0, a - b, '处')


def ratio_token(t):
    if '一半' in t or '二分之一' in t:
        return F(1, 2)
    m = re.search('(' + MAG + ')倍', t)
    if m and count(m[1]):
        return F(count(m[1]))
    m = re.search('(' + MAG + ')成', t)
    if m and count(m[1]):
        return F(count(m[1]), 10)
    return None


def compounds(P, text):
    if not safe(text) or len(P) < 3:
        return
    x = [p.x for p in P]
    outer = [p for p in P if ext(p)]
    inner = [p for p in P if not required(p)]
    ratio = ratio_token(text)
    if len(outer) == 2 and any(p.x > p.high for p in outer) and any(p.x < p.low for p in outer):
        if flags(text, '两笔 两个值 两个数 两项 这两个 两数 两者 它们') and flags(
            text, '超 越界 越限 出界 过界 外面'
        ):
            if (
                flags(text, '均值 平均 中点')
                and flags(text, '中心 正中 中值 中线')
                and len(set(map(mid, P))) == 1
                and not flags(text, '偏 高于 低于 还差 多出 移动 附近')
                and flags(text, '恰好 正好 刚好 正是 就是 回到')
            ):
                if flags(
                    text, '两个值平均 两个数平均 两者的均值 两个数的平均 两个值的均值 越限点的均值'
                ):
                    yield relation(
                        '上下越限实测均值相对共同中心的差',
                        text,
                        outer,
                        0,
                        avg([p.x for p in outer]) - mid(P[0]),
                    )
    if (
        ratio
        and len(P) >= 4
        and flags(text, '隔 间距 差值 相距 极差 跨度')
        and not flags(text, '比值 余量 平均数 扩大 缩小 变化率 多一倍 多两倍')
    ):
        if (
            flags(text, '上面两 下边两 上边两 前一对 第一对 前两笔 前两行 头两')
            and flags(text, '下面两 下边两 后面两 后一对 第二对 后两笔 后两行 末两')
            and len(P) in (4, 5)
        ):
            if flags(text, '第三 拿掉 中间') or len(P) == 4:
                if re.search(
                    r'(?:底下|下方|后面|后|末|第二|下边)(?:这|一|面)?对.{0,6}(?:间隔|距离|差值|差|极差|跨度)(?:正好|恰好)?是(?:上面|上方|前一|第一|前面|头|前|上边)',
                    text,
                ):
                    yield relation(
                        '末对差与首对差按倍数比较',
                        text,
                        (P[0], P[1], P[-2], P[-1]),
                        F(abs(x[1] - x[0])) * ratio,
                        abs(x[-1] - x[-2]),
                    )
    if (
        ratio
        and flags(text, '第一步 头一步 第一段增量')
        and flags(text, '第三格 第三项 第三点 第三行 第三笔 第三处')
        and flags(text, '第二格 第二项 第二点 第二行 第二笔 第二处')
    ):
        if re.search(
            r'(?:再加|再增|接着增加)(?:第一步|头一步|第一段增量)的.{1,4}倍(?:就|便|正好|才)?到第三', text
        ) and not flags(text, '先后倒过来 按大小 起算点不在'):
            if x[0] < x[1] and x[0] == P[0].low:
                yield relation(
                    '第二步增量与首步倍数比较', text, P[:3], F(x[1] - x[0]) * ratio, x[2] - x[1]
                )


def edgechain(P, text):
    for sent in operations(text):
        if not safe(sent) or flags(
            sent,
            '最小值 最大值 排列 排位 相对值 变化量 公差和 除去 每一组 大约 左右 允许 之后 不等于 非限内 没有 既往',
        ):
            continue
        point = None
        for c in sent.split(','):
            if not c:
                continue
            if (
                point
                and not flags(sent, '余量 角度 变化率 平均 均值 最大值 极差 之和 比率')
                and re.fullmatch(
                    '(?:还|也|仍|依旧|仍然)?(?:是|算|处于|属于|在|落在|归入)(?:严格)?(?:限内|带内|开区间内)',
                    c,
                )
            ):
                yield relation('沿用同一测点的判定', c, [point], '严格限内', point.state, '')
            point = None
            if flags(c, '和 与 偏差值 最高 最低 余下 每处 变为 不是'):
                continue
            if c.startswith(
                (
                    '最后一项',
                    '最后一行',
                    '最后一个',
                    '末处',
                    '末项',
                    '尾行',
                    '最后一点',
                    '最后一笔',
                    '最后一档',
                    '最后那笔',
                    '收尾那项',
                )
            ):
                point = P[-1]
            else:
                a = ORD.match(c)
                if a and positions(a, len(P)) and 1 <= positions(a, len(P)) <= len(P):
                    if len(list(ORD.finditer(c))) == 1 or '比' in c:
                        point = P[positions(a, len(P)) - 1]


def proof_sets(P, text):
    """Validated adjacent pair quotient, or explicit average of both excursions."""
    if not safe(text):
        return
    groups = re.findall(
        r'第([一二三四五六七八])([一二三四五六七八])(?:两)?(?:行|项|处|笔|格|点)(?:为|算|是|配成|成)?一对',
        text,
    )
    if (
        groups
        and len(P) == 2 * len(groups)
        and flags(text, '每对 各对')
        and flags(text, '带宽 公差宽')
        and flags(text, '实测差 差值 相差')
        and '占' in text
    ):
        ratio = ratio_token(text)
        if not ratio:
            return
        flat = [count(x) for pair in groups for x in pair]
        if set(flat) != set(range(1, len(P) + 1)):
            return
        for a, b in groups:
            u, v = P[count(a) - 1], P[count(b) - 1]
            if u.high - u.low != v.high - v.low:
                return
            yield relation(
                '配对实测差与本组公差带宽的比例',
                text,
                [u, v],
                ratio,
                F(abs(u.x - v.x), u.high - u.low),
                '倍',
            )


def bindings(board, draft):
    P = board.points
    out = defaultdict(list)
    for n, line in enumerate(draft, 1):
        t = clean(line)
        for a in directed(P, t):
            out[n].append(a)
        if n == 2:
            out[n].extend([*compounds(P, t), *edgechain(P, t), *proof_sets(P, t)])
    for n, v in retest_split(P, draft):
        out[n].append(v)
    return out


def correct_scope(f, b, text, items):
    """Only displace a weak inference when its particular proposition is verified."""
    n = f['section']
    q = clean(f['quote']).strip('。;,')
    typ = f['field']
    if f.get('authority') in ('direct', 'certificate') or f['verdict'] != RISK:
        return
    if (
        n == 8
        and typ in ('证据范围', '放行', '批次或客诉', '执行状态核证')
        and re.fullmatch(
            r'(?:尚未|未|暂未|并未|还未|没有|暂缓|不予|不|不能|不得)(?:予以|批准|允许|正式|办理)?(?:销项|结案|签署|签字|交付|放行|确认|批复|审批|关闭|转序|核销|归档|关单|批准|发货|出库)[。;.]*',
            text,
        )
    ):
        return '明确否定或暂缓处置，没有宣称已经完成。'
    if n != 2:
        return
    for item in items:
        if (
            item['match']
            and q == item['phrase']
            and typ in ('偏差', '实测', '端点差值', '上限', '下限', '越限幅度', '上界', '下界', '超差量')
        ):
            if item['operation'].startswith(('实测减', '上限减', '下限减')):
                return describe(item)
    if typ == '中心位置' and flags(q, '比正中 比中点 比中心') and flags(q, '薄 厚 高 低 小 大'):
        p = textref(q, b.points)
        if p:
            diff = F(p.x) - mid(p)
            if (diff < 0 and flags(q, '小 低 薄')) or (diff > 0 and flags(q, '大 高 厚')):
                if simple_number(q) is None and not flags(q, '未 不 假设 待核 预计 后来'):
                    return p.key + '相对中心的实际偏差为' + str(diff) + '微米。'
    if (
        typ in ('测点引用', '证据范围')
        and ('测点' in f['actual'] or '引用' in f['actual'])
        and not flags(text, '批次 全部合格 复测了 客户 机台 放行 另测')
    ):
        pairs = [a for a in items if a['operation'] == '配对实测差与本组公差带宽的比例']
        if pairs and len(pairs) * 2 == len(b.points) and all(x['match'] for x in pairs):
            if re.fullmatch(
                r'(?:第[一二三四五六七八]{2}(?:两)?(?:行|项|处|笔|格|点)(?:为|是|配成|成|算)?一对[,。;]*)+(?:每对|各对)[^,。;？!?]{2,35}[。;]*',
                text,
            ):
                return '按相邻并列点号配对，覆盖原表全部点号。' + '。'.join(describe(x) for x in pairs)


def refine(rows, draft, record):
    if len(rows) > 8 or record['v14']['status'] == 'unavailable':
        return record
    b = Ledger(rows)
    items = bindings(b, draft)
    if not items and not record['local']:
        return record
    fs = []
    amended = []
    for f in record['facts']:
        n = f['section']
        why = correct_scope(f, b, clean(draft[n - 1]), items.get(n, []))
        if why:
            fs.append(
                dict(
                    f,
                    prior=f,
                    actual=why,
                    verdict='语义已识别',
                    authority='rebound',
                    field='原表范围复验',
                )
            )
            amended.append(n)
        else:
            fs.append(f)
    for n, group in items.items():
        for item in group:
            if not item['match']:
                fs.append(
                    proof(
                        n,
                        item['phrase'],
                        '关系复验',
                        describe(item),
                        [b.points[i - 1] for i in item['rows']],
                    )
                )
    z = summarize(record, fs)
    assert z['needsHuman'] and z['manual'] == record['manual']
    assert set(record['local']) - set(z['local']) <= set(amended)
    z['v14'] = dict(
        record['v14'],
        priorRisks=record['local'],
        supplement={str(i): v for i, v in items.items()},
        amended=sorted(set(amended)),
    )
    return z
