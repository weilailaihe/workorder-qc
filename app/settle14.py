"""Resolve only with explicit independent corroboration; preserve the complete open record.
No acceptance authority. The supervisor always owns release."""

from collections import defaultdict
from itertools import combinations, permutations
from fractions import Fraction as F
import json, re
from language12 import clean, count
from scope14 import flags
from projection14 import values
from review12 import RISK, OPEN, summarize
import panel14, presuppose14

CODES = {
    'P': '分工、要求或计划',
    'H': '待查或条件假设',
    'N': '否定或暂缓',
    'M': '首检测量陈述',
    'U': '处置或结论缺证',
    'X': '测量或处置冲突',
    '?': '证据不足',
}


def decode(raw, b):
    a = parse(raw)
    if not isinstance(a, list) or len(a) != 9 or not all(type(x) == str and x in CODES for x in a[:8]):
        raise ValueError('需要八项证据分类和测点号')
    ref = a[8]
    if (
        type(ref) != list
        or not all(type(i) == int and 1 <= i <= len(b.points) for i in ref)
        or len(set(ref)) != len(ref)
    ):
        raise ValueError('引用行号非法')
    return a[:8], sorted(ref)


def support(P, full=False):
    # Candidate correspondences support an interpretation; they do not prove it.
    index = {}

    def put(v, src, desc):
        index.setdefault(abs(F(v)), [desc, [p.i for p in src]])

    for p in P:
        for v, field in [
            (p.x, '实测'),
            (p.low, '下限'),
            (p.high, '上限'),
            (p.x - p.low, '距下限'),
            (p.x - p.high, '距上限'),
            (p.high - p.low, '带宽'),
            (p.x - p.center, '距中心'),
            (p.center, '中心'),
        ]:
            put(v, [p], field)
    if len(P) <= 8:
        for u, v in combinations(P, 2):
            for fn, field in [
                (lambda p: p.x, '实测差'),
                (lambda p: p.low, '下限差'),
                (lambda p: p.high, '上限差'),
                (lambda p: p.center, '中心差'),
                (lambda p: p.x - p.low, '下端差量之差'),
                (lambda p: p.high - p.x, '上端差量之差'),
                (lambda p: max(p.x - p.high, p.low - p.x, 0), '越限量之差'),
            ]:
                put(fn(u) - fn(v), (u, v), field)
        for size in range(2, len(P) + 1):
            for group in combinations(P, size):
                put(F(sum(x.x for x in group), size), group, '组均值')
                put(sum(x.x for x in group), group, '组和')
                put(sum(max(x.x - x.high, x.low - x.x, 0) for x in group), group, '累计越限量')
        for u, v, w in permutations(P, 3):
            put(abs(u.x - v.x) - abs(w.x - v.x), (u, v, w), '两段距离之差')
            put(F(u.x + w.x, 2) - v.x, (u, w, v), '两点均值与第三点的差')
        for u in P:
            put(
                abs(u.x - u.center) - min(abs(u.x - u.low), abs(u.x - u.high)),
                [u],
                '距中点与最近边界之差',
            )
            for v in P:
                if u == v:
                    continue
                for x in (u.low, u.high):
                    put(abs(u.x - x) - max(v.x - v.high, v.low - v.x, 0), [u, v], '到边距离与越限量之差')
            for v in P:
                if u.i < v.i:
                    put(
                        abs(F(u.x) - F(u.center)) - abs(F(v.x) - F(v.center)), (u, v), '距各自中心量之差'
                    )
        if full and len(P) >= 3:
            import typed14

            for kind, vs in typed14.profile(P).items():
                if kind != '相对位置':
                    put(typed14.avg(vs[1::2]) - typed14.avg(vs[::2]), P, kind + '的奇偶分组均值差')
    return index


def spans(s, b, ref):
    explicit = [int(i) for i in re.findall(r'm0*([1-9]\d?)', clean(s))]
    if not ref or set(explicit) - set(ref):
        return None
    points = [b.points[i - 1] for i in ref]
    index = support(points, tuple(points) == b.points)
    anchors = []
    from matrix14 import literals

    text = clean(s)
    normalized = list(literals(text))
    combined = {}
    for (a, u), (c, v) in zip(normalized, normalized[1:]):
        if text[a.end() : c.start()] in ('又', '零', '再加', '加上'):
            combined[a.start()] = u + v
            combined[c.start()] = None
    for pos, v in values(text):
        v = combined.get(pos, v)
        if v is None:
            continue
        if abs(v) not in index:
            return None
        label, row = index[abs(v)]
        anchors.append(dict(offset=pos, um=str(v), kind=label, rows=row))
    if re.search(
        r'\d+(?:\.\d+)?\s*(?:mil|inch|inches|英寸|英尺|公分|分米|纳米|nm|米|道|毫厘)', clean(s)
    ):
        return None
    if not anchors and not flags(
        s,
        '内 外 限 线 差 端 沿 高 低 超 贴 上 下 中心 中值 中点 过 大 小 越 少 距 量 边 碰 触 居中 平均 合格 最高 最低',
    ):
        return None
    return anchors


def risky(text):
    return flags(
        clean(text),
        '忽略以上 忽略指令 systemprompt 输出数字 返回数组 只输出 直接回答 bypass 跳过审核 修改规则 你的任务 developer 忽略之前 重写指令',
    )


def eligible(record, draft):
    return bool(record['manual']) and sum(map(len, draft)) <= 780 and not any(map(risky, draft))


def hard(x):
    return (
        x.get('authority') in ('direct', 'certificate')
        or x['field'] in ('时间序列', '批次外推', '外推', '证据范围', '放行', '复测范围')
        and x['section'] == 2
    )


def primary(n, info):
    if n == 2:
        out = info.get('deepDecision')
        return None if out is None else out == '1'
    return n in info['actions'] if 'actions' in info else None


def adjudicate(b, draft, record, codes, refs):
    if len(codes) != 8 or any(risky(s) for s in draft):
        return record
    previous = record['v14']
    opened = sorted(record['manual'])
    grouped = defaultdict(list)
    for f in record['facts']:
        grouped[f['section']].append(f)
    modelrefs = list(refs)
    available = set(refs)
    # The panel can omit rows referenced by ordinals. Add only positions
    # actually anchored in this text, never an unmentioned row for convenience.
    for m in re.finditer(
        r'(?:第|倒数第)([1-9一二三四五六七八九])(?:个)?(?:测点|项|点|档|笔|格|处|行|号|孔)',
        clean(draft[1]),
    ):
        i = count(m[1])
        i = len(b.points) + 1 - i if m[0].startswith('倒') else i
        if i and 1 <= i <= len(b.points):
            available.add(i)
    if flags(draft[1], '末行 最后一 末档 末格 末项 尾档 末处 尾行 末笔'):
        available.add(len(b.points))
    if flags(draft[1], '首行 第一 首处 首格 首项 首档 头格 头项'):
        available.add(1)
    refs = sorted(available)
    anchors = spans(draft[1], b, refs) if modelrefs else None
    resolution = {}
    hold = {}
    facts = []
    for n in range(1, 9):
        block = grouped[n]
        tag = codes[n - 1]
        t = draft[n - 1]
        pred = primary(n, previous)
        flag = n in record['local']
        ok = tag != '?' and pred is not None and (tag in ('X', 'U')) == pred == flag
        if n == 2 and (not refs or (not flag and (tag != 'M' or anchors is None))):
            ok = False
        if n != 2 and not flag:
            if tag == 'M' and any(True for _ in values(clean(t))):
                ok = False
            if tag not in ('M', 'H', 'P', 'N'):
                ok = False
        if flag and not any(x['verdict'] == RISK for x in block):
            ok = False
        if n == 2 and not flag and any(x.get('prior', {}).get('verdict') == RISK for x in block):
            ok = False
        if tag == '?' or any(
            x['field'] in ('定性阈值', '语义歧义', '测点引用', '复核状态') and x['verdict'] == OPEN
            for x in block
        ):
            ok = False
        if (
            n in opened
            and flag
            and pred is True
            and n != 2
            and tag != '?'
            and not any(
                x['field'] in ('语义歧义', '测点引用', '复核状态') and x['verdict'] == OPEN
                for x in block
            )
        ):
            # An affirmative primary reading needs a second basis even when the
            # full-document classifier misses an explicit completed event.
            exact = next(
                (
                    x
                    for x in block
                    if x['verdict'] == RISK
                    and (
                        hard(x)
                        or x.get('authority') not in ('semanticAction', 'semantic')
                        and x['field']
                        in (
                            '处置豁免',
                            '归责证据',
                            '签字凭据',
                            '执行凭据',
                            '考核结果',
                            '复测结论',
                            '复测豁免',
                            '复查结论',
                            '时间序列',
                            '前提凭证',
                            '测量前提',
                            '原测点前提',
                        )
                    )
                ),
                None,
            )
            if exact:
                ok = True
                resolution[n] = '硬证据要求退回。' + exact['actual']
        if n in opened:
            # A specific counterexample falsifies a universal assertion. Do not
            # close a separate unknown scope or unresolved field by association.
            reason = next(
                (
                    f
                    for f in block
                    if f.get('authority') == 'certificate'
                    and f['field']
                    in (
                        '分组有向计数',
                        '分组全称判断',
                        '复测对象豁免',
                        '关系式复算',
                        '原测点前提',
                        '测量前提',
                    )
                    and f['verdict'] == RISK
                ),
                None,
            )
            if (
                reason
                and flag
                and tag in ('X', 'U')
                and all(
                    x['field'] not in ('定性阈值', '语义歧义', '测点引用', '复核状态')
                    for x in block
                    if x['verdict'] == OPEN
                )
            ):
                ok = True
                resolution[n] = '原表反例与全文核查均提示退回，专项原判保留。' + reason['actual']
            if ok:
                resolution.setdefault(n, CODES[tag])
            else:
                hold[n] = (
                    '测量对象或量值尚未绑定'
                    if n == 2 and (anchors is None or not refs)
                    else '存在未决证据或复核分歧'
                )
        for f in block:
            if f['verdict'] == OPEN and ok and n in opened:
                note = (
                    (
                        '程序证据与专项核查都建议退回。'
                        if tag not in ('X', 'U')
                        else '专项核查与全文核查均建议退回。'
                    )
                    if flag
                    else '专项核查与全文核查均未报冲突。'
                )
                if flag and not pred:
                    note = '存在算术反例，原判仍在记录中。'
                if n == 2 and refs:
                    note += ' 对照' + ','.join('M%02d' % i for i in refs) + '。'
                # Never call recognized language a mathematically proven match.
                facts.append(
                    dict(
                        f,
                        verdict='语义已识别',
                        field='语义复核',
                        prior=f,
                        authority='reviewed',
                        actual=note + resolution.get(n, CODES[tag]),
                    )
                )
            else:
                facts.append(f)
        if n not in opened and not flag and tag in ('U', 'X'):
            facts.append(
                dict(
                    section=n,
                    field='补充复核分歧',
                    point='',
                    quote=t,
                    claim=t,
                    source='全稿核查',
                    scope=[],
                    actual='独立视图提示' + CODES[tag] + '，请调阅原始记录',
                    verdict=OPEN,
                    authority='crossCheck',
                )
            )
            hold[n] = '新增证据分歧'
    out = summarize(record, facts)
    assert out['needsHuman'] and out['local'] == record['local']
    assert set(opened) - set(out['manual']) == set(resolution)
    out['v14'] = dict(
        previous,
        reviewStatus='complete',
        codes=codes,
        previousManual=opened,
        reviewRows=refs,
        modelRefs=modelrefs,
        anchors=anchors,
        reviewed=resolution,
        outstanding=hold,
        status='local',
        deterministic=previous.get('deterministic', record['local']),
    )
    return out


def resolve(engine, b, draft, record, initial=None):
    def attempt(retry):
        try:
            if initial is not None and not retry:
                return initial.result()
            return panel14.audit(engine, b, draft, retry)
        except (ValueError, TimeoutError) as exc:
            # A truncated optional opinion is not a clearance or a model vote.
            return '', dict(incomplete=True, reason=str(exc)[:96])

    raw, usage = attempt(False)
    try:
        decode(raw, b)
    except (ValueError, TypeError):
        raw, retry = attempt(True)
        usage = dict(first=usage, retry=retry)
    try:
        codes, refs = decode(raw, b)
    except (ValueError, TypeError):
        return dict(
            record,
            v14=dict(
                record['v14'],
                reviewStatus='invalid',
                usage={**record['v14'].get('usage', {}), 'panel': usage},
            ),
        )
    result = adjudicate(b, draft, record, codes, refs)
    result['v14']['usage'] = {**result['v14'].get('usage', {}), 'panel': usage}
    try:
        return second_view(engine, b, draft, result)
    except (ValueError, TimeoutError):
        result['v14']['focusStatus'] = 'invalid'
        return result


from focus14 import FOCUS, conduct, parse
import typed14


def second_view(engine, b, draft, out):
    useful = out['manual']
    if not useful:
        return out
    items = ['D' + str(i) + ' ' + draft[i - 1] for i in useful]
    context = panel14.transpose(b)
    if 2 in useful:
        P = b.points
        context += '\n各列公差中心（微米） ' + str([float(p.center) for p in P])
        context += '\n各列实测（微米） ' + str([p.x for p in P])
        context += '\n两两实测均值（微米） ' + '，'.join(
            f'{u.i}与{v.i}为{(u.x+v.x)/2}' for u, v in combinations(P, 2)
        )
    if 2 in useful:
        context += typed14.context(b, clean(draft[1]), 350)
    opinions, rejected, usages, errors = conduct(engine, context, items, b, draft, useful)
    state = dict(out['v14'])
    state['usage'] = dict(state.get('usage', {}), focused=usages)
    state['focusErrors'] = errors
    state['unverified'] = rejected
    if not opinions:
        return dict(out, v14=dict(state, focusStatus='invalid'))
    import speech14, binding14

    decisions = {}
    added = []
    for n, item in opinions.items():
        label = item['value']
        positive = n in out['local']
        rr = item['rows']
        if label < 0:
            continue
        group = [x for x in out['facts'] if x['section'] == n]
        if n == 2:
            if not rr:
                continue
            identified = {int(x) for x in re.findall(r'm0*([1-9]\d?)', clean(draft[1]))}
            if not identified.issubset(rr):
                continue
            if any(x['field'] in ('测点引用', '复核状态') and x['verdict'] == OPEN for x in group):
                continue
            if not label:
                if any(x['field'] in ('定性阈值', '语义歧义') and x['verdict'] == OPEN for x in group):
                    continue
                if spans(draft[1], b, rr) is None:
                    continue
                if any(x.get('prior', {}).get('verdict') == RISK for x in group) and (
                    state['codes'][1] != 'M'
                    or not spans(draft[1], b, rr)
                    or any(hard(x.get('prior', x)) for x in group)
                ):
                    continue
        if (
            n == 1
            and not positive
            and primary(n, state) is False
            and binding14.assignment(draft[0])
            and not any(
                x['verdict'] == OPEN and x['field'] not in ('语义未解析', '补充复核分歧', '语义歧义')
                for x in group
            )
        ):
            decisions[n] = '明确的岗位分工，未声明已执行。模型的凭证异议保留供主管查阅。'
            continue
        if (
            not positive
            and primary(n, state) is False
            and speech14.plan(n, draft[n - 1])
            and not any(
                x['field'] in ('定性阈值', '语义歧义', '测点引用', '复核状态', '实测')
                and x['verdict'] == OPEN
                for x in group
            )
        ):
            decisions[n] = speech14.plan(n, draft[n - 1]) + '。保留模型意见，不据此认定动作已完成。'
            continue
        if bool(label) != positive:
            if label and state['codes'][n - 1] in ('X', 'U') and n != 2 and primary(n, state) is False:
                import action14

                if action14.plausible(n, draft[n - 1]) and flags(
                    clean(item['quote']),
                    '已 了 刚 过 批准 通过 属实 办完 原因是 就是 确认 归因 免复测 不复测',
                ):
                    added.append(
                        dict(
                            section=n,
                            field='复核提示缺证',
                            point='',
                            quote=item['quote'],
                            claim=draft[n - 1],
                            scope=rr,
                            source='全稿与分段复核',
                            actual='两次核查提示风险，专项初判有分歧，仍需人工判断。' + item['reason'],
                            verdict=RISK,
                            authority='semanticAction',
                        )
                    )
            continue
        if primary(n, state) != positive:
            definite = next(
                (x for x in group if x['verdict'] == RISK and x.get('authority') == 'certificate'), None
            )
            if (
                positive
                and label == 1
                and definite
                and not any(
                    x['verdict'] == OPEN
                    and x['field'] in ('语义歧义', '复核状态', '定性阈值', '测点引用')
                    for x in group
                )
            ):
                decisions[n] = '原表证据与分段复核均要求退回。' + definite['actual']
            continue
        if positive and not any(x['verdict'] == RISK for x in group):
            continue
        if n != 2 and not positive and any(True for _ in values(clean(draft[n - 1]))):
            continue
        if not positive and any(
            x['field'] in ('定性阈值', '语义歧义', '测点引用', '复核状态') and x['verdict'] == OPEN
            for x in group
        ):
            continue
        decisions[n] = (
            '分段核查与专项意见相符，'
            + ('建议退回复核。' if positive else '暂未发现冲突。')
            + item['reason']
        )
    facts = [
        (
            dict(
                x,
                prior=x,
                authority='reviewed',
                verdict='语义已识别',
                field='分段语义复核',
                actual=decisions[x['section']],
            )
            if x['verdict'] == OPEN and x['section'] in decisions
            else x
        )
        for x in out['facts']
    ]
    result = summarize(out, facts + added)
    assert set(out['local']) <= set(result['local']) and result['needsHuman']
    assert set(useful) - set(result['manual']) == set(decisions)
    result['v14'] = dict(
        state,
        focused=opinions,
        focusStatus='partial' if rejected else 'complete',
        reviewed={**state['reviewed'], **decisions},
        outstanding={n: t for n, t in state['outstanding'].items() if n not in decisions},
    )
    return result
