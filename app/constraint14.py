"""Closed propositions over ledger rows and evidence scope.

The parser accepts only fully consumed predicates. Unknown tails, additional
events and cross-check disagreements remain in review. No model or file I/O.
"""

import re
from collections import defaultdict
from fractions import Fraction
from language12 import clean, count
from ledger14 import Ledger
from review12 import summarize, OPEN, RISK
from certificates14 import proof
from supplement14 import relation, describe
from typed14 import simple_number


def take(text, words):
    for key in sorted(words.split(), key=len, reverse=True):
        if text.startswith(key):
            return key, text[len(key) :]
    return '', text


def strip1(s, words):
    return take(s, words)[1]


def amount(s):
    parsed = simple_number(s)
    if (
        parsed
        and parsed[:2] == (0, len(s))
        and s.endswith(('毫米', '微米', '厘米', 'mm', 'μm', 'um', '丝'))
    ):
        return parsed[2]


def target(P, t):
    """Unambiguous point group, never the order of magnitude."""
    label, t = take(t, '首尾 头尾 两端 中间 当中 前 后 奇数 偶数 全部 所有 末 尾 最后 首 第一')
    if label == '第一' and t[:1] in '十百一两二三四五六七八12345678':
        return (), t
    if not label:
        full = re.match(
            '^([一二两三四五六七八1-8])(?:个测点|行|处|项|格|点|笔|孔)(?=都|全|均|各|按|相邻|依次|逐项)',
            t,
        )
        if full and count(full[1]) == len(P):
            return P, t[full.end() :]
        a = re.match(r'(?:第([一二两三四五六七八1-8])|m0?([1-8])(?!\d))', t)
        if not a:
            return (), t
        i = count(a[1] or a[2])
        if not 1 <= i <= len(P):
            return (), t
        rest = t[a.end() :]
        if a[1]:
            word, rest = take(rest, '个测点 个数 行 处 项 格 点 笔 孔 个')
            if not word:
                return (), t
        return P[i - 1 : i], rest
    size, t = take(t, '一 两 二 三 四 五 六 七 八 1 2 3 4 5 6 7 8')
    word, t = take(t, '个测点 个数 行 处 项 格 点 笔 孔 个')
    if not word:
        return (), t
    n = count(size) if size else 0
    if n > len(P):
        return (), t
    if label in ('头尾', '首尾', '两端'):
        if len(P) < 2:
            return (), t
        g = (P[0], P[-1])
    elif label in ('中间', '当中'):
        if not n or (len(P) - n) % 2:
            return (), t
        i = (len(P) - n) // 2
        g = P[i : i + n]
    elif label in ('前', '后'):
        if not n:
            return (), t
        g = P[:n] if label == '前' else P[-n:]
    elif label in ('奇数', '偶数'):
        g = P[0 if label == '奇数' else 1 :: 2]
    elif label in ('全部', '所有'):
        g = P
    else:
        g = P[:1] if label in ('首', '第一') else P[-1:]
    return (g if not n or len(g) == n else ()), t


def operand(P, t):
    group, t = target(P, strip1(t, '把 将 取 用'))
    if not group:
        return
    measurement, t = take(strip1(t, '的'), '实测值 实测 读数 测量值')
    if not measurement:
        return
    op, t = take(
        t, '相加 求和 之和 的和 合计 相加的和 加总 均值 的均值 的平均数 的平均值 平均值 乘以 放大'
    )
    factor = Fraction(1)
    if op in ('乘以', '放大'):
        k, t = take(t, '一 两 二 三 四 五 六 七 八 九 十 1 2 3 4 5 6 7 8 9')
        if not k or (op == '放大' and not t.startswith('倍')):
            return
        factor = count(k)
        if t.startswith('倍'):
            t = t[1:]
    elif op in ('均值', '的均值', '的平均数', '的平均值', '平均值'):
        factor = Fraction(1, len(group))
    elif not op and len(group) != 1:
        return
    formula = '(' + '+'.join(p.key for p in group) + ')'
    if factor != 1:
        formula += '×' + str(factor)
    return group, factor * sum(p.x for p in group), formula, t


def evaluate_math(P, t):
    selected = ()
    if t.startswith(('只看', '仅看', '只取', '仅取')):
        head, sep, t = t.partition(',')
        if not sep:
            return
        selected, tail = target(P, head[2:])
        if tail or not selected:
            return
    a = operand(P, t)
    if not a:
        return
    points, v, name, tail = a
    op, tail = take(
        strip1(tail, ','), '再减掉 再减去 减去 减掉 加上 再加上 离 距 然后减去 再减 减 加'
    )
    if op:
        b = operand(P, tail)
        if not b:
            return
        pts, r, n, tail = b
        points = points + pts
        if op in ('离', '距'):
            verb, tail = take(strip1(tail, ','), '还差 尚差 差 还少')
            if not verb:
                return
            name = n + '−' + name
            v = r - v
            if verb == '差':
                name = '绝对值' + '(' + name + ')'
                v = abs(v)
        elif '减' in op:
            name += '−' + n
            v -= r
        else:
            name += '+' + n
            v += r
    if selected and set(points) != set(selected):
        return
    op2, s = take(strip1(tail, ','), '所得为 等于 结果是 结果为 差为 还剩 剩下 剩 得 计 是 为 合为')
    if op2 == '差为' and '减' not in op:
        return
    if not op2 and op not in ('离', '距'):
        return
    y = amount(s)
    if y is not None:
        return relation(name, t, points, y, v)


def extreme(P, t):
    g, s = target(P, t)
    if len(g) != 1:
        return
    p = g[0]
    comp, s = take(s, '最靠近 最接近 最贴近 最远离')
    bound, s = take(s, '上界 上限 下界 下限')
    if not comp or not bound:
        return
    verb, s = take(strip1(s, ','), '还余 剩 余 还差 尚余')
    if not verb:
        return
    y = amount(s)
    if y is None:
        return
    dist = (lambda q: q.high - q.x) if bound.startswith('上') else (lambda q: q.x - q.low)
    if any(dist(q) < 0 for q in P):
        return
    best = (max if comp == '最远离' else min)(dist(q) for q in P)
    return [
        relation(p.key + '距' + bound, t, [p], y, dist(p)),
        relation(comp + bound + '的间距与' + p.key + '间距对照', t, P, dist(p), best),
    ]


def distribute(P, t):
    g, s = target(P, t)
    if len(g) < 2:
        return
    word, s = take(s, '距 距离 离')
    if not word:
        return
    edge, s = take(strip1(s, '各自的 各自 本行 自己的'), '上限 上界 下限 下界')
    op, s = take(s, '分别为 分别是 依次是 依次为')
    if not edge or not op:
        return
    fields = re.split('[和、及与]', s)
    if len(fields) != len(g):
        return
    unit = next((u for u in ('毫米', '微米', '厘米', 'mm', 'μm', 'um') if s.endswith(u)), None)
    if not unit:
        return
    out = []
    for p, v in zip(g, fields):
        if not v:
            return
        y = amount(v)
        if y is None:
            y = amount(v + unit)
        if y is None:
            return
        out.append(
            relation(
                p.key + '距' + edge, t, [p], y, abs((p.high if edge[0] == '上' else p.low) - p.x)
            )
        )
    return out


def no_touch(P, t):
    # The omitted subject must come from exactly one preceding point.
    clauses = t.split(',')
    if len(clauses) != 2:
        return
    g, desc = target(P, clauses[0])
    if len(g) != 1:
        return
    if not re.fullmatch(r'(?:高于|高过|低于|低过|超过)(?:上界|下界|上限|下限)[^,;。]+', desc):
        return
    if amount(desc[4:]) is None:
        return
    p = g[0]
    neg, edge = take(clauses[1], '没碰 没有触及 未触及 没有碰到 未碰到 没触到 没有触到')
    if not neg or edge not in ('上界', '上限', '下限', '下界'):
        return
    dist = p.high - p.x if edge[0] == '上' else p.x - p.low
    if dist < 0:
        return
    return relation(
        p.key + '与' + edge + '有正间距', clauses[1], [p], '是', '是' if dist else '否', ''
    )


def vector(P, t):
    """Each quantifier is bound to one ordered row vector, not a loose number."""
    pts, s = target(P, t)
    if not pts:
        return
    each, body = take(s, '分别 依次 都是 全部 全都 各自 均 都 各')
    if not each:
        body = s
    states = {
        '触上限 碰上限 贴上界 触顶 到顶 压上线 触上线': '触上限',
        '触下限 碰下限 贴下界 触底 到底 压下线 触下线': '触下限',
        '越上限 超上限 高于上限 越上界 越顶': '越上限',
        '越下限 低于下限 跌破下限 越下界': '越下限',
        '严格限内 严格在限内 落在开区间内': '严格限内',
    }

    def pred(c):
        return next((state for lex, state in states.items() if c in lex.split()), None)

    if each in ('分别', '依次'):
        items = re.split('[、与和]', strip1(body, '是 为'))
        if len(items) == len(pts) and all(pred(x) for x in items):
            return [
                relation(p.key + '位置', t, [p], pred(c), p.state, '') for p, c in zip(pts, items)
            ]
        return
    state = pred(body)
    if state and (len(pts) == 1 or each):
        return [relation(p.key + '位置', t, [p], state, p.state, '') for p in pts]
    if body in ('没超', '没越线', '未越界', '没超限', '未超差', '未越线', '没有越界') and (
        len(pts) == 1 or each
    ):
        return [
            relation(p.key + '未越界', t, [p], '是', '否' if p.state.startswith('越') else '是', '')
            for p in pts
        ]
    if body in ('没踩边', '都没碰边', '没碰边', '没触线', '未触及端点') and (len(pts) == 1 or each):
        return [
            relation(p.key + '未触限', t, [p], '是', '否' if p.state.startswith('触') else '是', '')
            for p in pts
        ]
    if body in ('恰在中心', '正好居中', '落在正中', '位于中点', '正居中', '正好在中值') and (
        len(pts) == 1 or each
    ):
        return [
            relation(p.key + '中心偏差', t, [p], 0, Fraction(2 * p.x - p.low - p.high, 2))
            for p in pts
        ]
    ref, s = take(
        body,
        '距最近端点 距近端 离最近的界线 离近端 越界 超差 高出上限 低于下限 超过上限 距上限 距下限',
    )
    if not ref or (not each and len(pts) > 1):
        return
    y = amount(strip1(s, '为 是 了'))
    if y is None:
        return
    out = []
    for p in pts:
        a, b = p.x - p.high, p.low - p.x
        if ref in ('越界', '超差', '高出上限', '低于下限', '超过上限'):
            if y <= 0:
                return
            z = b if ref == '低于下限' else a if '上限' in ref else max(a, b, 0)
        elif ref in ('距上限', '距下限'):
            z = abs(a if '上限' in ref else b)
        else:
            z = min(abs(a), abs(b))
        out.append(relation(p.key + ref, t, [p], y, z))
    return out


def sequence(P, t):
    pts, s = target(P, t)
    if len(pts) < 2:
        return
    s = strip1(strip1(s, '的'), '实测读数 实测值 读数 实测')
    order, s = take(s, '从小到大排序后 从小到大排 由大到小排 按原表顺序 按行 按顺序 按原顺序')
    s = strip1(s, ',')
    if order in ('从小到大排序后', '从小到大排', '由大到小排'):
        pts = tuple(sorted(pts, key=lambda p: p.x, reverse=order.startswith('由大')))
    typ, s = take(
        s,
        '相邻各差 相邻相差 相邻实测相差 相邻间隔都是 相邻间隔均为 每一步增加 每次加 依次增加 依次减少 逐项增加 逐项减少 逐次递增 逐次递减 每次减 依次加 依次减 每步增加 每步减少',
    )
    if not typ:
        return
    y = amount(s)
    if y is None or y <= 0:
        return

    def delta(a, b):
        gap = b.x - a.x
        if typ.startswith('相邻'):
            return abs(gap)
        return -gap if '减' in typ else gap

    return [
        relation(a.key + '→' + b.key + typ, t, [a, b], y, delta(a, b)) for a, b in zip(pts, pts[1:])
    ]


def predicates(P, t):
    # Accept only a conjunction of complete predicates; never strip conditionals.
    clauses = t.split(',')
    out = []
    for c in clauses:
        vec = vector(P, c) or sequence(P, c) or distribute(P, c)
        if vec is None:
            return
        out.extend(vec)
    return out


def numeric(P, line):
    for sentence in re.split('[。;]', line):
        if not sentence:
            continue
        q = evaluate_math(P, sentence)
        if q:
            yield sentence, [q]
            continue
        q = extreme(P, sentence) or sequence(P, sentence) or predicates(P, sentence)
        if q:
            yield sentence, q
            continue
        chunks = sentence.split(',')
        if len(chunks) >= 3 and all(vector(P, c) for c in chunks[:-2]):
            tail = ','.join(chunks[-2:])
            q = extreme(P, tail)
            if q:
                yield tail, q
                continue
        q = no_touch(P, sentence)
        if q:
            yield q['phrase'], [q]


CHECK = '复测 重验 复验 复核 复查 重测 验证 再检 再测 复检'
ACTION = '销项 结案 关单 放行 签字 关闭 发货 归档 转序 交付 出库 核销 解封'
RESULT = '恢复 恢复正常 回稳 达标 合格 正常 通过 已恢复 已合格 已达标'
AUTH = (
    '质量部 品质部 质量经理 技术部 客户 主管 品管部 负责人 质检员 质量主管 经理 质检部 质量负责人'
)


def speech(t):
    """A single speech act with no trailing material or embedded commitment."""
    if len(t) > 70 or not t:
        return
    op, s = take(
        t,
        '看不出 尚看不出 暂时看不出 无从判断 无法断定 不能断定 无法确认 无法证明 尚不能确定 没有证据表明 难以断定',
    )
    if op:
        subj, s = take(
            s, '刀具 夹具 刀头 折刀 工装 砂轮 刀片 模具 量具 机床 设备 模芯 夹头 刀刃 冷却液'
        )
        effect = strip1(s, '已经 已 发生了 存在 出现了 发生 出现')
        if (
            subj
            and effect in '磨钝 磨损 松动 失效 变形 偏移 损坏 破损 偏心 钝化 故障 漂移 振动'.split()
        ):
            return '明确表示现有证据不足以断言原因，未作归因。'
    condition, s = take(t, '稳定 达标 合格 恢复正常 回稳 清理 调整 修整 返工 更换 切换')
    post, s = take(s, '后 之后 以后 再后')
    test, s = take(strip1(s, '重新 再 还需 需要 应当 应 须'), CHECK)
    if (
        condition
        and post
        and test
        and (not s or re.fullmatch('[一二两三四五六七八1-8](?:项|处|行|格|笔|点|个测点)', s))
    ):
        return '以未来条件为前提安排复核，不能据此认定已稳定或已完成。'
    when, s = take(t, CHECK)
    if when:
        before, s = take(s, '之前 前 未完成前 结束之前 完成之前 完成前 之前先')
        stop, s = take(strip1(s, ','), '不要 禁止 不得 不许 不能 切勿 不可 先别 别')
        writing, s = take(
            s, '写 写明 填 填写 写成 写上 声称 宣称 标注 记录为 登记为 记作 填成 判为 认定为 标为'
        )
        if before and stop and writing and s in (RESULT + ' ' + ACTION).split():
            return '禁止提前填写结果，没有声称结果已发生。'
    cond, s = take(t, '即使 即便 就算 哪怕 纵使 若 如果 假如')
    if cond:
        event, s = take(s, CHECK)
        result, s = take(s, RESULT)
        if not (event and result):
            return
        s = strip1(strip1(s, ','), '也 仍 仍然 也仍')
    obligation, s = take(s, '必须 须 需要 需 应当 要 还须 还需 必须先 应')
    wait, s = take(s, '等 等到 等待 待 经 取得 获得 先等')
    issuer, s = take(s, AUTH)
    sign, s = take(s, '批准 签字 确认 签批 审批 书面批准 核准 许可 同意 授权')
    modal, s = take(strip1(strip1(s, '后 以后 之后'), ','), '才可 才能 方能 方可 才允许 才可以')
    if obligation and wait and issuer and sign and modal and s in ACTION.split():
        return '授权被列作后续动作的前置条件，未声称取得授权。'


def external(c):
    which, s = take(
        c, '前一 上一 上个 上一整 前面一 昨天那 上次那 上班那 隔壁那 另外一 另一 其余那'
    )
    lot, s = take(s, '批 箱 筐 篮 托 盘 组 袋 车 包 桶 堆 件')
    if not which or not lot:
        return
    s = strip1(s, '的工件 的零件 工件 零件 产品 货 料')
    s = strip1(s, '全都 全部 都 全 均 现 现在 目前 眼下')
    loc, s = take(s, '已在 还在 已经在 进了 已到 已经到了 在 放在 堆在 转到 送到 已送到 正在')
    place, s = take(
        s,
        '生产线 装配线 客户仓库 产线 仓库 待检区 隔离区 包装线 发运区 车间 仓内 线边 总装线 装配工位 返工区 货架上 下道工序 检验区 库房 客户现场',
    )
    if loc and place and s in ('', '了', '上', '里', '内', '那边', '等待处理'):
        return '该句陈述另一批物料所在位置，首检读数不能证明去向。请核对该批次的流转记录。'


def derived_value(P, line, record):
    """A derived scalar is not an additional measured value.

    Supersede only a duplicated single-reading diagnostic, never an
    independent measurement, a witness contradiction or an open objection.
    """
    index = {}
    for statement in re.split('[。;]', line):
        if not statement or line.count(statement) != 1:
            continue
        node = evaluate_math(P, statement)
        if not node or not node['match'] or len(set(node['rows'])) < 2:
            continue
        operands = set(node['rows'])
        refs = set()
        for f in record['facts']:
            if f['section'] != 2 or f.get('authority') or f['verdict'] != RISK:
                continue
            if clean(f['quote']).strip('。;') != statement or f['field'] != '实测':
                continue
            if len(f.get('scope', [])) != 1:
                continue
            ref = f['scope'][0]
            if ref not in operands or f.get('point') != P[ref - 1].key:
                continue
            if f.get('readingUm') != P[ref - 1].x:
                continue
            try:
                expected = Fraction(str(f.get('claimedUm')))
            except (TypeError, ValueError, ZeroDivisionError):
                continue
            if expected == Fraction(node['expected']):
                refs.add((ref, str(f['claimedUm'])))
        if refs:
            index[statement] = (refs, operands)
    return index


def redundant(f, q, index):
    if f.get('authority') or f['section'] != 2 or f['verdict'] != RISK:
        return False
    refs, operands = index.get(q, (set(), set()))
    if not refs:
        return False
    if f['field'] == '实测':
        return any(
            f.get('scope') == [ref]
            and f.get('point') == 'M%02d' % ref
            and str(f.get('claimedUm')) == val
            for ref, val in refs
        )
    return f['field'] == '证据范围' and any(
        f.get('actual') == '第%d行实测与首检不符' % ref for ref in operands
    )


def audit(rows, draft, record):
    if len(rows) > 8 or record['v14']['status'] == 'unavailable' or record['v14'].get('failures'):
        return record
    P = Ledger(rows).points
    lines = [clean(line).strip('。;') for line in draft]
    covered = defaultdict(dict)
    notes = []
    more = []
    for n, t in enumerate(lines, 1):
        if n == 2:
            for scope, items in numeric(P, t):
                msg = '。'.join(describe(x) for x in items)
                notes.append(
                    dict(section=n, span=scope, reason=msg, ok=all(x['match'] for x in items))
                )
                for c in [scope] + scope.split(','):
                    if c and t.count(c) == 1:
                        covered[n][c] = msg
                for x in items:
                    if not x['match']:
                        more.append(
                            proof(
                                n, scope, '表达式核对', describe(x), [P[i - 1] for i in x['rows']]
                            )
                        )
        elif n >= 3:
            reason = speech(t)
            if reason:
                covered[n][t] = reason
                notes.append(dict(section=n, span=t, reason=reason, ok=True))
            if not any(
                w in t
                for w in '如 若 假设 例如 是否 可能 传言 听说 ? “ ” " 不 未 无 待 或 也许 说法 估计 据说 比方 设想 假定 预计 假想 传闻 也许 猜 测试句 否认 能否 请查 拟 计划 建议 将 难道 似乎 尚 希望 但愿'.split()
            ):
                for c in re.split('[,;。]', t):
                    why = external(c)
                    if why:
                        more.append(
                            dict(
                                proof(n, c, '批次去向', why, []),
                                source='本单证据范围',
                                authority='scopeEvidence',
                            )
                        )
                        notes.append(dict(section=n, span=c, reason=why, ok=False))
    if not notes:
        return record
    derived = derived_value(P, lines[1], record)
    fs = []
    for f in record['facts']:
        n = f['section']
        q = clean(f['quote']).strip('。;')
        auth = f.get('authority')
        reason = covered[n].get(q)
        if (
            reason
            and f['verdict'] in (OPEN, RISK)
            and auth not in ('certificate', 'direct', 'crossCheck', 'disagreement')
        ):
            explicit = (
                n != 2
                and (
                    not reason.startswith('以未来')
                    or (f['verdict'] == OPEN and f['field'] == '定性阈值')
                )
                and auth in (None, 'speech', 'semanticAction', 'pending')
                and q == lines[n - 1]
            )
            bound = n == 2 and (
                f['verdict'] == OPEN
                and f['field']
                in ('测点与范围', '语义歧义', '同组端距', '语义未解析', '偏差', '上限', '下限')
                or f['field'] in ('上限', '下限')
                and q.startswith(('没', '未'))
            )
            if explicit or bound or redundant(f, q, derived):
                f = dict(
                    f,
                    prior=f,
                    actual=reason,
                    source='整句约束核验',
                    authority='resolvedScope',
                    verdict='语义已识别',
                )
        fs.append(f)
    z = summarize(record, fs + more)
    z['v14'] = dict(
        record['v14'],
        closedChecks=notes,
        beforeClosed=dict(local=record['local'], manual=record['manual']),
    )
    assert z['needsHuman']
    return z
