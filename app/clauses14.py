"""Bounded event frames and row-set witnesses. No file access or reference labels."""

from dataclasses import dataclass
from fractions import Fraction as F
from collections import defaultdict
import re
from constraint14 import take, strip1, target, amount
from language12 import clean, count
from ledger14 import Ledger
from review12 import summarize, OPEN, RISK
from certificates14 import proof
from speech14 import EVENTS, RETEST


def has(text, terms):
    return any(word in text for word in terms.split())


def lex(words):
    return re.compile(
        '|'.join(map(re.escape, sorted(set(words.split()), key=lambda k: (-len(k), k))))
    )


MOTION = '移开 移走 移交 拿走 撤下 撤走 取走 取下 拿开 搬出 转走 取出 挪走 搬走 送去 搬回 撤回 撤离 摘下 卸下 撤出 清走 移到 放进 运回 抬走 取回 拦截 扣住 移除'
DOCUMENT = (
    '生效 实施 发布 投入使用 执行 落地 施行 宣贯 签发 开始使用 颁布 启用 上线 停用 作废 换版 发至'
)
INSPECTION = '抽查 抽验 抽检 巡检 检查 复查 核查 审核 审查 点验 验收 核验 巡查 确认 学习 讲解 培训 考核 宣贯 签署 抄送'
VERB = lex(' '.join(EVENTS.values()) + ' ' + MOTION + ' ' + DOCUMENT + ' ' + INSPECTION)
DOC = '规程 流程 制度 规范 细则 作业书 指导书 规定 措施 规章 标准 操作卡 作业卡 点检表 防错表 要求 文件 规约 方案 管理办法 检验卡 手册 清单 控制计划 准则'
MODAL = '若 倘 假设 如有 如果 一旦 假如 即便 即使 可能 或许 疑似 是否 据说 听说 预计 看看 能否 何时 哪天 哪位 有无 计划 打算 拟 将要 希望 预定 准备 建议 尽量 争取 暂定 提醒 应该 应当 必须 需 申请 请 务必 待核 查明 以便 确认是否 考虑 不要 禁止 不得 除非 以防 希望 有待 还要 才能 要求核实 设想 问问 时再 之后再 未来 明天 下周 稍后 但愿 也许 例如 比如 举例 似乎 或者 假定 传闻 声称'
NEG = '无法 无从 不 未 别 没 免于 无须 无法 尚待 否认 难以 并非 并无 并未 莫 暂缓'
EVID = '当时 今天 昨日 昨天 上周 上月 今早 今晨 早上 早已 下午刚 昨晚 方才 先前 刚才 刚刚 之前已经 目前已经 事后 已经 现已 早就 已 刚 实际上 实为 此前 当班就 上个班'
SELF = '亲自 亲手 本人 经手 亲眼 当场 自己亲手'
BOUNDARY = '触限 贴边 触边 压线 碰线 踩线 临界 卡线 到限 贴线 触线 碰边 正好压线 等于上限 等于下限'
OUT = '越界 越线 超差 出界 超限 越限'
EXEMPT = '免做 免予 不用 无需 不必 不需要 免去 免于 跳过 省去 取消 不再 不作 不做 豁免 免 不用再 不用做 不必再 无须再 无须'
OBJECT = lex(BOUNDARY + ' ' + OUT)
TEST = lex(RETEST + ' 回测 重新测量 再次测量 二次测量 重新检测 再查 复核 重量 重量一次')
ADVERS = '不过 其实 但 实际上 可是 然而 却 倒是 而是 至于 事实上'


def units(text):
    """Contrast can reset a negated act. A question or quotation never becomes testimony."""
    if any(q in text for q in '“”「」"《》?？吗么'):
        return
    for sentence in re.split('[。;!\n]', text):
        if not sentence:
            continue
        context = ''
        for v in sentence.split(','):
            if not v:
                continue
            c = lex(ADVERS)
            parts = c.split(v)
            for j, s in enumerate(parts):
                if not s:
                    continue
                # Preserve a reporting or hypothetical frame across punctuation.
                if j == 0 and context and not has(s, SELF + ' ' + EVID):
                    yield s, True
                else:
                    yield s, False
            context = has(v, MODAL + ' 不能证明 不能认定 并非 不是说 没有证据 否认 未确认 无法确定')


def exception(P, s):
    hit = OBJECT.search(s)
    if not hit or has(
        s,
        '取消免 不免 不得免 不能免 免不了 暂不免 未免 禁止免 不允许 不同意 不批准 不可 不应 不准 不能 不是 并非 反对 拒绝 否决 还要 均须 必须 拟 例子 假如 是否 待确认 不代表 不意味着 不等于 可能 讨论 考虑 无法',
    ):
        return
    if has(s[: hit.start()], NEG + ' ' + MODAL):
        return
    state = '触' if hit[0] in BOUNDARY.split() else '越'
    group = tuple(p for p in P if p.state.startswith(state))
    if not group:
        return
    tail = s[hit.end() :]
    m = TEST.search(tail)
    if not m or m.end() != len(tail):
        return
    begin = tail[: m.start()]
    # Require an unambiguous waiver of the retest, not of a different action.
    option = next(
        (w for w in sorted(EXEMPT.split(), key=len, reverse=True) if begin.endswith(w)), None
    )
    if not option:
        return
    who = begin[: -len(option)]
    if not re.fullmatch(
        r'[的这那共计一二两三四五六七八1-8个处支项行笔点格档样件数均都可全则也可以]*', who
    ):
        return
    if s[: hit.start()] and not re.fullmatch(
        r'[凡对属于本次这那两三四五六七八各所有恰好正好完全]*', s[: hit.start()]
    ):
        return
    return group


def effect(s):
    """A witnessed transition takes precedence over an unrelated negative clause."""
    if has(
        s,
        MODAL
        + ' '
        + NEG
        + ' 可由 可请 等到 之前 以便 之后 可能性 担心 将来 是否 何时 准备 核实一下 如果说 据称 好像 才可 请问 再说 核对一下 明早 将由 将于 务必 看能 也可 以后 才能 待查 拟定 如何 要由 由谁 打算 负责 提议 假定 反例 推测 预想 传言 是否 已否 未知 应由',
    ):
        return
    verbs = list(VERB.finditer(s))
    for m in verbs:
        left, right = s[: m.start()], s[m.end() :]
        if right.startswith(
            (
                '再',
                '时',
                '前',
                '后',
                '才',
                '就',
                '之前',
                '之后',
                '以后',
                '完再',
                '了再',
                '了就',
                '完后',
                '了才',
                '后再',
                '的计划',
                '是否',
                '了吗',
                '的话',
                '为止',
            )
        ):
            continue
        personally = has(left, SELF)
        if personally and has(
            left, '要 想 可 应 须 将 能 倒不如 好让 让 安排 需要 等 轮到 明早 先由'
        ):
            continue
        if personally and (
            right
            in (
                '了',
                '的',
                '过',
                '过的',
                '完了',
                '好了',
                '完的',
                '下来的',
                '走了',
                '过了',
                '出去的',
                '回来的',
                '的了',
                '完毕',
                '完成',
            )
            or has(left, EVID)
            and not right
        ):
            return '本人经手的动作需要签收或操作记录', m[0]
        if (
            m[0] in DOCUMENT.split()
            and has(left, DOC)
            and not has(
                left,
                '要 会 让 将 可 应 待 须 能 看 查 确保 推动 拟议 关于 何时 如果 之后 以待 盼 考虑',
            )
        ):
            if (
                right
                in ('了', '过', '至今', '以来', '完毕', '完成', '已完成', '有效', '在用', '并执行')
                or has(left, EVID)
                and not right
            ):
                return '制度状态已被表述为事实，需要版本或发布记录', m[0]
            if right.startswith(('并', '且', '同时', '及', '后又')) and any(
                v[0] in INSPECTION.split()
                and right[v.end() - m.end() :]
                in ('过', '了', '过了', '完成', '完毕', '结束', '通过', '过一次', '完成了')
                for v in verbs
                if v.start() > m.end()
            ):
                return '制度状态及后续核查均缺少执行凭证', m[0]
        if (
            m[0] in MOTION.split()
            and has(left, EVID)
            and right in ('了', '的', '完毕', '完成', '过', '过了', '走了')
        ):
            return '物料流转需对应工单与经办凭证', m[0]


def planned(s):
    """Conditional correction with a bare predicate, no past-tense outcome."""
    condition, s = take(
        strip1(s, '若是 若 如果 万一 一旦 假如 如'),
        '偏 松 歪 斜 变形 松动 偏移 跑偏 偏斜 磨损 磨钝 变松 变形 失效 损坏 超出 越界 超差 超限 破损 卡住 卡死 不稳 不准 不合适 不合格 过紧 过松',
    )
    if not condition:
        return
    past, s = take(s, '了 时 后 的话 则')
    op, s = take(strip1(s, ','), '就可 可以 可 就 便 则 再 不妨 需 应 须 应当 记得 先 及时 请')
    if not op or not past and op in ('就', '便'):
        return
    s = strip1(s, '重新 再次 适当 试着 先 再 重新再 及时')
    if (
        s
        in '更换 调整 调 校 调节 校正 重调 装 拆装 重装 换 修 磨 试 换新 拧紧 紧固 重设 设定 调整位置 修正 找正 调平 拆 换掉 调换 对中 夹紧 检查 加固 复检 复测 返修 更换刀具 重做 重装夹 定位 校准 重校'.split()
    ):
        return '条件触发后的建议措施，未宣称处理完成。'


def process(P, n, s):
    if n == 5 and planned(s):
        return planned(s)
    if n != 3:
        return
    # Fully consumed end-state observation plus request(s) for the affected row set.
    needs = {p.i for p in P if p.state != '严格限内'}
    seen = set()
    measured = []
    for clause in re.split('[,;。]', s):
        group, what = target(P, clause)
        if len(group) == 1:
            what = strip1(what, '还 刚好 恰好 正好 正 又 也')
            verb, e = take(what, '到 碰到 触及 压在 等于 落在 达到 贴着')
            edge, suf = take(e, '上限 下限 上界 下界')
            if verb and edge and suf in ('了', '上', '上了', ''):
                p = group[0]
                if p.x != (p.high if edge[0] == '上' else p.low):
                    return
                measured.append(p.key + '为' + p.state)
                continue
        op = TEST.search(clause)
        if op and op.end() == len(clause):
            ids = clause[: op.start()]
            ids = strip1(ids, '请 应 需')
            ids = re.sub('(请|都要|都需|应当|应|需|须|都|均)$', '', ids)
            if not re.fullmatch(r'[一二三四五六七八1-8和与及、]+', ids):
                return
            seen.update(count(i) for i in ids if i in '一二三四五六七八12345678')
            continue
        act = next(
            (
                a
                for a in ['单放', '隔离', '分开存放', '暂扣', '留置', '单独放']
                if clause.endswith(a)
            ),
            None,
        )
        if (
            not act
            or len(clause) > 8
            or has(clause, NEG + ' ' + EVID + ' 已 了 全部 整批 全批 其余 其他 刚 已经 均 统统 都')
        ):
            return
    if measured and needs and seen == needs:
        return '、'.join(measured) + '。所请求的复测集合与触限、越限行一致，未声称已完成。'


def pairset(P, t):
    """Partition, state, common means and relative spans must all be identifiable."""
    if (
        len(P) < 4
        or len(P) % 2
        or has(
            t, NEG + ' ' + MODAL + ' 引用 吗 ? “ ” 参考 将 估计 约 差不多 之前 原先 以前 重排 排序'
        )
    ):
        return
    groups = {}
    covered = set()
    lines = re.split('[,;。]', t)
    for j, c in enumerate(lines):
        m = re.fullmatch(
            r'([一二三四五六七八1-8])[、和与及]?([一二三四五六七八1-8])(?:两处|两笔|两项|两格|两个|号|项|处|行|点)?(?:都|均|各)?(.+)',
            c,
        )
        if not m:
            break
        ids = [count(m[1]), count(m[2])]
        if len(set(ids)) != 2 or max(ids) > len(P) or set(ids) & covered:
            return
        covered.update(ids)
        group = [P[i - 1] for i in ids]
        st = next(
            (
                k
                for k, v in [
                    ('越', '在外头 跑到外头 出格 越界 在外面 越限 超差 越线 超限 出线 在外'),
                    ('触', BOUNDARY + ' 抵边 压边 碰到边界 到边 触到边界'),
                    (
                        '严',
                        '落在里面 留在里面 在里头 在内 在里面 在区间内 在限内 严格限内 在内侧 居内',
                    ),
                ]
                if m[3] in v.split()
            ),
            None,
        )
        if not st or st in groups:
            return
        groups[st] = group
    if len(covered) != len(P):
        return
    notes = []

    def match(label, v, y):
        notes.append((label, str(v), str(y)))

    for k, g in groups.items():
        for p in g:
            match(p.key + '状态', p.state[0], k)
    span = {k: abs(g[0].x - g[1].x) for k, g in groups.items()}
    means = [F(sum(p.x for p in g), 2) for g in groups.values()]

    def identify(c):
        kind, c = take(c, '最大 最小 最宽 最窄 触限 贴边 碰边 压线 越界 越限 超差 限内 内侧')
        pair, c = take(c, '一组 那一组 组 这组 那组 一对 那一对 对 那对 这对')
        if not pair or not kind:
            return None, c
        if kind in ('最大', '最宽'):
            v = max(span.values())
        elif kind in ('最小', '最窄'):
            v = min(span.values())
        else:
            v = span.get(
                '越'
                if kind in ('越界', '越限', '超差')
                else '严' if kind in ('限内', '内侧') else '触'
            )
        return v, strip1(strip1(c, '的'), '跨度 实测差 间距 差值 极差 实测间隔')

    compared = False
    for c in lines[len(groups) :]:
        if c in (
            '按这样搭对',
            '按以上分组',
            '以上分组',
            '按此分组',
            '分组后',
            '这样配对',
            '按上述配对',
        ):
            continue
        scope, s = take(c, '每对 各对 各组 每组 所有组')
        if scope:
            mean, s = take(strip1(s, '的'), '均值 平均值 平均数 实测均值')
            if not mean or strip1(s, '都 均') not in ('相同', '相等', '一样', '一致'):
                return
            match('分组均值', means, [means[0]] * len(means))
            continue
        x, s = identify(c)
        if x is None:
            return
        if s.startswith('比'):
            y, s = identify(s[1:])
            if y is None:
                return
            direction, s = take(s, '多 大 高 少 低 小 宽 窄')
            if not direction:
                return
            sign = 1 if direction in ('多', '大', '高', '宽') else -1
            s = strip1(s, '出 了')
            if re.fullmatch('[一二两三四五六七八九1-9]成', s):
                z = F(y * count(s[0]), 10)
            elif re.fullmatch('[0-9]{1,3}%', s):
                z = F(y * int(s[:-1]), 100)
            else:
                z = amount(s)
            if z is None:
                return
            match('跨度差 μm', x - y, sign * z)
            compared = True
        else:
            y = amount(strip1(s, '只隔 只有 相隔 间隔 为 等于 是 相差 差 隔'))
            if y is None:
                return
            match('跨度 μm', x, y)
    if not compared:
        return
    return notes


def bound_points(P, c):
    group, tail = target(P, c)
    if group:
        return group
    m = re.match('^([一二两三四五六七八1-8])(?:号|行|项|格|笔|点|处|档)', c)
    if m and 0 < count(m[1]) <= len(P):
        return [P[count(m[1]) - 1]]
    if c.startswith(('末笔', '末行', '末处', '末项', '末格', '末点', '最后一')):
        return [P[-1]]
    if c.startswith(('首笔', '首行', '首项', '头一', '第一')):
        return [P[0]]
    return ()


def witness(P, clause, y, alltext):
    g = bound_points(P, clause)
    if not g:
        return
    if len(g) == 2 and has(clause, '实测差 间隔 相隔 相距 相差'):
        value = abs(g[0].x - g[1].x)
        if value == y:
            return '、'.join(p.key for p in g) + '间隔 ' + str(y) + ' μm'
    if len(g) != 1:
        return
    p = g[0]
    low = p.x - p.low
    high = p.high - p.x
    center = F(low - high, 2)
    metrics = []
    upper = has(clause, '上端 上界 上沿 上限 顶 大端 上线')
    lower = has(clause, '下端 下界 下沿 下限 底 小端 下线')
    if not upper and not lower:
        if alltext.startswith(('按上端', '照上限', '以上限看')):
            upper = True
        if alltext.startswith(('按下端', '照下限', '以下限看')):
            lower = True
    if has(clause, '中值 中心 正中 中点'):
        if has(clause, '多 大 高 厚 深'):
            metrics = [('高于中心', center)]
        elif has(clause, '小 低 少 薄 浅'):
            metrics = [('低于中心', -center)]
        else:
            metrics = [('距中心', abs(center))]
    elif upper != lower:
        inside = has(clause, '内 余 还差 才到 还剩')
        outside = has(clause, '越 超 以外 外 过线 高出上 低过下 低于下')
        if inside and outside:
            return
        distance = high if upper else low
        name = '上限' if upper else '下限'
        if inside:
            metrics = [('距' + name + '内侧', distance)]
        elif outside:
            metrics = [('越' + name, -distance)]
        elif has(clause, '到 距 离'):
            metrics = [('距' + name, abs(distance))]
    elif has(clause, '实测 读数 量得 测得'):
        metrics = [('实测', p.x)]
    elif has(clause, '欠 少 偏小 超小'):
        metrics = [('低于下限', -low)]
    elif has(clause, '超大 偏大 多出'):
        metrics = [('高于上限', -high)]
    for op, val in metrics:
        if val == y:
            return p.key + op + ' ' + str(y) + ' μm'


def assisted(P, t, info):
    """Corroboration, not a proof of an entire sentence. Only unopposed reviews."""
    from projection14 import values

    focus = info.get('focused', {}).get('2', {})
    if info.get('reviewStatus') != 'complete' or info.get('focusStatus') != 'complete':
        return
    if info.get('deepDecision') != '0' or info.get('codes', [])[1:2] != ['M']:
        return
    if focus.get('value') != 0 or clean(focus.get('quote', '')).strip('。;') != t:
        return
    if set(focus.get('rows', [])) != set(range(1, len(P) + 1)):
        return
    if has(
        t,
        '? “ ” 计划 假定 假如 可能 客户 批量 整批 复测 重量 容许 忽略 估计 约 大概 原来 大致 至少 以内 不少于 如果 即使 暂时 假设 是否 也许 多半 误差范围 规定 英尺 英寸 纳米',
    ):
        return
    notes = []
    for c in re.split('[,。;]', t):
        vs = list(values(c))
        if not vs:
            continue
        if len(vs) != 1:
            return
        y = vs[0][1]
        msg = witness(P, c, y, t)
        if not msg:
            return
        notes.append(msg)
    if not notes:
        return
    if len(notes) < 2:
        return
    if has(t, '从小到大 递增') and any(a.x >= b.x for a, b in zip(P, P[1:])):
        return
    if has(t, '从大到小 递减') and any(a.x <= b.x for a, b in zip(P, P[1:])):
        return
    return '、'.join(notes)


def verify(rows, draft, prior):
    if prior['v14'].get('status') == 'unavailable' or prior['v14'].get('failures') or len(rows) > 8:
        return prior
    P = Ledger(rows).points
    history = []
    extra = []
    changed = {}
    weak = {}

    def flag(n, c, key, why, g):
        history.append(dict(section=n, quote=c, reason=why, kind='缺证或冲突'))
        extra.append(dict(proof(n, c, key, why, g), source='分句核对与证据范围'))

    lines = [clean(s).strip('。;') for s in draft]
    for n, t in enumerate(lines, 1):
        if n == 2:
            pairs = pairset(P, t)
            if pairs:
                errors = [f'{a} 原表 {v}，声称 {y}' for a, v, y in pairs if v != y]
                if errors:
                    flag(n, t, '分组关系', '。'.join(errors), P)
                else:
                    changed[n] = '测点覆盖且互不重复，' + '，'.join(
                        a + ' ' + v for a, v, y in pairs
                    )
            elif n in prior['manual'] and n not in prior['local']:
                info = prior['v14']
                msg = assisted(P, t, info)
                if msg:
                    weak[n] = (
                        '逐项数值和原表相符，三路本机复核意见一致。'
                        + msg
                        + '。语义依据仍需主管核对。'
                    )
            continue
        act = process(P, n, t)
        if act:
            changed[n] = act
            continue
        for c, guarded in units(t):
            if guarded:
                continue
            exempt = exception(P, c)
            if exempt:
                flag(
                    n,
                    c,
                    '复测范围',
                    '、'.join(p.key for p in exempt) + ' 属于必须隔离复测的测点，不能直接豁免。',
                    exempt,
                )
            event = effect(c)
            if event:
                flag(n, c, '执行凭证', '“' + event[1] + '”' + event[0] + '，首检原表不能证实。', [])
    if not extra and not weak and not changed:
        return prior
    fs = []
    for f in prior['facts']:
        n = f['section']
        v = f['verdict']
        authority = f.get('authority')
        supported = False
        if n in changed:
            if n == 2:
                supported = (
                    v == RISK
                    and authority == 'semantic'
                    or v == OPEN
                    and f['field'] in ('测点与范围', '语义歧义', '语义未解析', '语境待核')
                )
            else:
                supported = authority in ('speech', 'scoped', None) and f['field'] in (
                    '语义未解析',
                    '执行状态核证',
                    '执行凭据',
                    '语气与作用域',
                    '凭证与状态',
                )
        if n in weak:
            supported = (
                v == OPEN
                and authority in (None, 'scope')
                and f['field'] in ('测点与范围', '语义歧义', '语境待核', '语义未解析')
            )
        if supported and v in (OPEN, RISK):
            why = changed.get(n) or weak[n]
            f = dict(
                f,
                prior=f,
                actual=why,
                authority='clauseVerified',
                verdict='语义已识别',
                source='分句核对',
            )
            note = dict(
                section=n,
                quote=lines[n - 1],
                reason=why,
                kind='复算或语气复核' if n in changed else '辅助核对',
            )
            if note not in history:
                history.append(note)
        fs.append(f)
    if not history:
        return prior
    z = summarize(prior, fs + extra)
    assert z['needsHuman']
    z['v14'] = dict(
        prior['v14'],
        clauseNotes=history,
        beforeClause=dict(local=prior['local'], manual=prior['manual']),
    )
    return z


def first_pass(rows):
    """No model, no report decision. A measurement-only view of the saved revision."""
    from ledger14 import mm

    return dict(
        phase='measurements',
        needsHuman=True,
        checks=[
            dict(
                key=p.key,
                minimum=mm(p.low),
                maximum=mm(p.high),
                reading=mm(p.x),
                state=p.state,
                explanation=p.verdict,
                retest=p.state != '严格限内',
                gap=min(abs(p.high - p.x), abs(p.x - p.low)),
            )
            for p in Ledger(rows).points
        ],
    )
