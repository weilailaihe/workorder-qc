"""Product of assertions: the reading and its deviation are independently testable.
Full clause coverage is required; no negation stripping or external state.
"""

from fractions import Fraction as F
import re
from language12 import clean
from ledger14 import Ledger
from constraint14 import target, take, strip1, amount
from certificates14 import proof
from review12 import summarize
from supplement14 import relation, describe

SCALAR = re.compile(r'([+-]?\d{1,7}(?:\.\d{1,7})?)(毫米|厘米|微米|丝|mm|cm|μm|um)?')
FACTORS = {
    '毫米': 1000,
    '微米': 1,
    '厘米': 10000,
    '丝': 10,
    'mm': 1000,
    'cm': 10000,
    'μm': 1,
    'um': 1,
}


def number(text):
    match = SCALAR.match(text)
    if not match:
        return
    raw, unit = match.groups()
    if not unit and '.' not in raw:
        return
    return F(raw) * FACTORS[unit or '毫米'], text[match.end() :], unit


def compound(points, c):
    group, body = target(points, c.replace('测点', '点').replace('测项', '项'))
    if len(group) != 1:
        return
    p = group[0]
    head = strip1(strip1(body, '的'), '实测值 读数 实测 数值 初测值 测量值 初测 测得 为')
    num = number(strip1(head, '是 为 : ='))
    if not num:
        return
    reading, tail, unit = num
    tail = strip1(strip1(tail, ','), '实测值 它 该值 即 实际上 已')
    verb, tail = take(tail, '超过 超出 超 高于 高过 大于 低于 低过 小于 高出 距 离 比')
    if not verb:
        return
    edge, tail = take(
        strip1(tail, '本行 其 该点'), '上限 下限 上界 下界 上沿 下沿 上端 下端 中心 中点 中值'
    )
    if not edge:
        return
    if verb == '比':
        verb, tail = take(tail, '高出 高 大 多 低 少 小')
        if not verb:
            return
    explicit = tail.startswith(('的量', '的幅度', '的距离'))
    tail = strip1(tail, '的量为 的幅度为 的距离是 的距离为 为 是 了 仅 :')
    magnitude = number(tail)
    if magnitude:
        delta, rest, u2 = magnitude
        if rest or not u2 and unit not in (None, '毫米', 'mm'):
            return
    else:
        delta = amount(tail)
        if delta is None:
            return
    if delta < 0:
        return
    ref = p.high if edge[0] == '上' else p.low if edge[0] == '下' else F(p.low + p.high, 2)
    diff = p.x - ref
    if verb in ('距', '离'):
        actual = abs(diff)
        op = '实测与' + edge + '的绝对差'
    elif verb in ('低于', '低过', '小于', '低', '少', '小') or (
        verb.startswith('超') and edge[0] == '下'
    ):
        actual = -diff
        op = edge + '减实测'
    else:
        actual = diff
        op = '实测减' + edge
    if (
        verb not in ('距', '离')
        and delta == ref
        and actual > 0
        and not explicit
        and verb not in ('多', '少', '高', '大', '低', '小')
        and '比' not in c
    ):
        return [
            relation('实测读数', c, [p], reading, p.x),
            relation('所引用的' + edge, c, [p], delta, ref),
        ]
    delta_check = relation(op, c, [p], delta, actual)
    if verb not in ('距', '离') and not delta and not actual:
        delta_check.update(
            operation='是否严格越过比较值', expected='是', actual='否', unit='', match=False
        )
    return [relation('实测读数', c, [p], reading, p.x), delta_check]


def scan(P, t):
    for s in re.split('[。;!\n]', clean(t)):
        if not s or any(
            k in s
            for k in [
                '假设',
                '举例',
                '否认',
                '若',
                '假如',
                '如果',
                '并非',
                '不是',
                '可能',
                '应该',
                '复测后',
                '重测后',
                '复检',
                '修正后',
                '预测',
                '原计划',
                '改为',
                '误写',
                '错误示例',
                '改成',
                '预计',
                '比如',
                '下次',
                '“',
                '”',
                '"',
                '?',
                '复量',
                '未来',
                '重排',
                '倒序',
                '从小到大',
                '降序',
                '升序',
                '原文称',
                '有人说',
                '听说',
                '有待',
                '待确认',
                '待核',
                '估计',
                '极限情况',
                '不应',
                '不能',
                '是否',
                '公分',
                '英寸',
                '单位为',
                '以下均以',
                '不代表',
                '复测值',
            ]
        ):
            continue
        # Ignore a subclause only if the preceding header is a table description.
        head, colon, suffix = s.partition(':')
        if colon and re.fullmatch(
            '(?:本件|本单|原表|首件|首检|记录|首检记录|共|测量表|首件记录|实测|测量|点位|尺寸|原始记录|原表共|首检共|测量结果)[共一二两三四五六七八1-8项点行格处笔测个]*',
            head,
        ):
            s = suffix
        parts = s.split(',')
        for i, x in enumerate(parts):
            checks = compound(P, x)
            if not checks and i + 1 < len(parts):
                checks = compound(P, x + ',' + parts[i + 1])
            if checks:
                yield from checks


def pending(text):
    s = strip1(text, '本单 本件 这件 本次')
    action, s = take(
        s,
        '复测 重测 复量 复验 首检结果 首件结果 评审 复检 验证 验收 复测结果 效果验证 复查 试验 试装 复核',
    )
    if not action:
        return False
    state, s = take(s, '尚未 暂未 还未 未 还没 尚待 待 等待 仍未 还没有 没有')
    if not state:
        return False
    if state.endswith('待'):
        return (
            s
            in '评审 主管确认 评审确认 审核 复核 确认 复测 复验 签批 核实 核验 安排 实施 执行'.split()
        )
    return s in '进行 实施 做 做过 执行 完成 安排 开始 开展 启动'.split()


def confirm(rows, draft, result):
    if result['v14']['status'] == 'unavailable':
        return result
    p = Ledger(rows).points
    steps = list(scan(p, draft[1]))
    deferred = pending(clean(draft[5]).strip('。;'))
    if not steps and not deferred:
        return result
    fs = []
    for f in result['facts']:
        if (
            deferred
            and f['section'] == 6
            and f['verdict'] == '矛盾或缺证'
            and f.get('authority') == 'semanticAction'
            and clean(f['quote']).strip('。;') == clean(draft[5]).strip('。;')
        ):
            f = dict(
                f,
                prior=f,
                authority='eventScope',
                verdict='语义已识别',
                actual='仅陈述未做或待确认，没有报告复测结果。',
            )
        fs.append(f)
    for step in steps:
        if not step['match']:
            fs.append(
                proof(
                    2,
                    step['phrase'],
                    '读数与偏差独立核验',
                    describe(step),
                    [p[step['rows'][0] - 1]],
                )
            )
    z = summarize(result, fs)
    z['v14'] = dict(result['v14'], jointChecks=steps, awaitingReview=deferred)
    assert (
        z['needsHuman']
        and z['manual'] == result['manual']
        and set(result['local']) - set(z['local']) <= ({6} if deferred else set())
    )
    return z
