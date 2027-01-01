"""Typed, local relations over a first-article table. No report or test-set identifiers."""

from decimal import Decimal
from language12 import WORDS, clauses
from facts12 import evidence, Table

# A second lexical view keeps compatibility decisions isolated.
EXTENSIONS = {
    'midpoint': '中心值 中心 中值 中点 中线 中心线 中间值',
    'width': '宽度 带宽 宽 跨度',
    'spread': '极差 全距',
    'maximum': '最大值 最高值 最大 最高',
    'minimum': '最小值 最低值 最小 最低',
    'tolerance': '公差区间 公差范围 规格区间 允许区间',
    'all': '各 全表 整表 全部',
    'gap': '离 相距 间距 差距 差额',
    'basis': '按 按照 依据 基于 根据 参照 依照 采用 参看',
    'release': '出库 发运 发货 交货 装运 出厂 转入下道工序 转下一工序 出站',
    'ability': '准许 许可 准予 获准 同意 批准',
    'deny': '无从 未获 不许 不予 禁止 严禁 不容 不准',
    'confirm': '判明 断言 认定 断定 查实 认准 证实 断定',
    'blame': '归咎 归责 追责 负全责 担责 责任方',
    'training': '培训 施教 宣贯',
    'finish': '结束 办结 完成 完毕 落实 做完 结束了',
    'missing': '缺乏 欠缺 缺少 暂缺',
    'predicate': '为 是 有 尚有 还有 等于 即为',
    'question': '能否 可否 是否 吗 么',
}
LEXICON = WORDS | {w: k for k, words in EXTENSIONS.items() for w in words.split()}
WIDTH = max(map(len, LEXICON))


def parse(s):
    return list(clauses(s, LEXICON, WIDTH))


def result(name, valid, why, ids=(), kind='relation'):
    return evidence(name, valid, why, ids, kind, True)


def numeric(c, table, n):
    r = c.roles
    if c.unresolved or r & {
        'hyp',
        'ask',
        'question',
        'deny',
        'approx',
        'transform',
        'or',
        'condition',
        'intent',
        'prior',
        'after',
        'retest',
        'other',
        'waive',
    }:
        return
    if len(set(c.ids)) != len(c.ids) or not set(c.ids) <= table.rows.keys():
        return
    sizes = c.words('size')
    if len(sizes) > 1 or r & {'count', 'release', 'blame', 'cause', 'approval', 'good', 'lot'}:
        return
    size = sizes[0] if sizes else None
    directions = c.words('up', 'down')
    bounds = c.words('lo', 'hi')
    points = c.words('id')
    if len(directions) > 1 or len(bounds) > 1:
        return

    def equal(label, expected, ids, kind, source):
        return result(
            label,
            expected == size.value,
            f'{source}，应为 {expected} μm，原文 {size.value} μm',
            ids,
            kind,
        )

    # A premise is present-tense evidence even if the action after it is only planned.
    if n in (3, 4, 5, 6, 7) and len(points) == 1 and bounds and directions and size and 'basis' in r:
        w = points[0]
        i = w.value
        bound = bounds[0]
        op = directions[0]
        if not c.words('basis')[0].pos < w.pos < op.pos < bound.pos < size.pos:
            return
        if any(t.pos < size.pos for t in c.words('process', 'control', 'finish')):
            return
        if op.text not in ('高于', '高出', '超过', '大于', '低于', '低出', '小于', '超出'):
            return
        if op.text in ('超出', '超过') and bound.role == 'lo':
            return
        a, b, x = table.rows[i]
        ref = b if bound.role == 'hi' else a
        direction = 1 if op.role == 'up' else -1
        return result(
            '措施引用的差值',
            x - ref == direction * size.value and size.value > 0,
            f'M{i:02} 实测 {x} − {bound.text} {ref} = {x-ref} μm，原文有符号差 {direction*size.value} μm',
            [i],
            'basis',
        )
    if n not in (2, 4) or r & {
        'pending',
        'control',
        'process',
        'basis',
        'finish',
        'ability',
        'done',
        'in',
        'out',
        'edge',
        'range',
        'opp',
    }:
        return
    # Require a complete local numerical predicate. Unknown content cannot retract an alert.
    if any(
        t.role == 'text' and t.text not in ' 的之与和及出现在处于差所示上为含从同由' for t in c.tokens
    ):
        return
    if len(points) == 1 and size and 'tolerance' in r and not directions and not bounds:
        point = points[0]
        i = point.value
        a, b, _ = table.rows[i]
        prop = c.words('midpoint', 'width')
        if (
            len(prop) == 1
            and point.pos < prop[0].pos < size.pos
            and not r & {'observed', 'gap', 'up', 'down', 'compare', 'maximum', 'minimum', 'spread'}
        ):
            if prop[0].role == 'midpoint':
                return equal('公差中心', Decimal(a + b) / 2, [i], 'property', f'({a} + {b}) ÷ 2')
            return equal('公差宽度', b - a, [i], 'property', f'{b} − {a}')
    if (
        len(points) == 2
        and directions
        and not bounds
        and not size
        and not r & {'gap', 'maximum', 'minimum', 'tolerance', 'eq', 'compare', 'pair'}
    ):
        left, right = points
        op = directions[0]
        if left.pos < op.pos < right.pos and op.text in ('高于', '大于', '低于', '小于', '超过'):
            x, y = [table.rows[i][2] for i in c.ids]
            check = x > y if op.role == 'up' else x < y
            return result(
                '测点读数比较',
                check,
                f'按原句顺序实测分别为 {x}、{y} μm，核对“{op.text}”',
                c.ids,
                'ordering',
            )
    if (
        len(points) == 1
        and size
        and bounds
        and 'gap' in r
        and not directions
        and not r & {'tolerance', 'compare', 'maximum', 'minimum', 'observed'}
    ):
        i = points[0].value
        a, b, x = table.rows[i]
        if (
            points[0].pos < bounds[0].pos < size.pos
            and a < x < b
            and any(w.text in ('余量', '距离', '相距', '距', '离') for w in c.words('gap'))
        ):
            ref = b if bounds[0].role == 'hi' else a
            return equal('限内间距', abs(x - ref), [i], 'distance', f'|{x} − {ref}|')
    if (
        not r & {'observed', 'all'}
        or r & {'midpoint', 'tolerance', 'width', 'compare', 'pair'}
        or bounds
        or directions
    ):
        return
    data = [row[2] for row in table.rows.values()]
    if not points and size and (('spread' in r) or {'minimum', 'maximum', 'gap'} <= r):
        if size.pos < max(w.pos for w in c.words('spread', 'maximum', 'minimum', 'gap')):
            return
        return equal(
            '实测极差',
            max(data) - min(data),
            table.all,
            'aggregate',
            f'最大读数 {max(data)} − 最小读数 {min(data)}',
        )
    if len(points) == 1 and not size and len(c.words('maximum', 'minimum')) == 1:
        v = max(data) if 'maximum' in r else min(data)
        return result(
            '极值所在测点',
            table.rows[points[0].value][2] == v,
            f'全表对应极值为 {v} μm',
            c.ids,
            'extreme',
        )


def actions(c, n):
    r = c.roles
    if n < 3 or r & {'hyp', 'question', 'ask', 'condition', 'cause'}:
        return
    # Resolve negative operators only when their entire complement is bounded.
    core = [t.role for t in c.tokens if t.role != 'time']
    if core == ['deny', 'release'] and c.words('deny')[0].text in (
        '暂停',
        '禁止',
        '不得',
        '不准',
        '不许',
        '严禁',
        '不予',
        '不可',
        '不能',
    ):
        return result('处置限制', True, '仅限制当前动作，不能充当已处置的凭证', kind='restriction')
    if core == ['deny', 'confirm', 'lot', 'good'] and c.words('deny')[0].text in (
        '不能',
        '无法',
        '无从',
        '不可',
        '不',
        '未',
        '尚未',
    ):
        return result(
            '结论范围', True, '原文否定作出批次结论的依据，没有声明整批合格', kind='disclaimer'
        )
    if n == 4 and {'blame', 'agent'} <= r and not r & {'deny', 'pending', 'inspect'}:
        if 'confirm' in r or 'done' in r or any(w.text in ('归咎', '归责') for w in c.words('blame')):
            return result(
                '责任证明', False, '责任认定需要调查证据，首检记录不足以归责', kind='attribution'
            )
    if (
        n in (5, 7)
        and {'training', 'finish'} <= r
        and not r & {'deny', 'pending', 'after', 'prior', 'inspect', 'ability'}
    ):
        if c.words('training')[0].pos < c.words('finish')[-1].pos and 'done' in r:
            return result('执行凭证', False, '已实施的培训需附签到或完成记录', kind='execution')
    if 'release' not in r or r & {'deny', 'pending', 'absence', 'missing', 'after'}:
        return
    # Only a permission or execution can consume a prior missing prerequisite.
    # Context is bounded to the preceding comma clause; no propagation through a full stop.
    for act in c.words('release'):
        before = {w.role for w in c.tokens if w.pos < act.pos}
        if core == ['done', 'release'] and c.words('done')[0].text in ('已', '已经', '现已', '确已'):
            return result(
                '执行凭证', False, f'{act.text}被表述为已完成，需补充执行及授权记录', kind='execution'
            )
        if not before & {'ability', 'override', 'sequence', 'done'}:
            continue
        gate = bool('prior' in before and before & {'approval', 'retest', 'inspect', 'proof'})
        p = c.previous
        if p and (p.ids or 'count' in p.roles or 'other' in r):
            # Do not transfer a local hold to a different point or an unresolved group.
            if not (c.ids and c.ids == p.ids and 'count' not in p.roles):
                p = None
        if (
            p
            and p.roles & {'approval', 'retest', 'proof', 'inspect'}
            and p.roles & {'deny', 'pending', 'missing', 'absence'}
        ):
            gate = True
        if any(
            t.pos > act.pos and t.role in ('proof', 'condition', 'inspect', 'approval', 'ask')
            for t in c.tokens
        ):
            continue
        # A denied lot-level conclusion also blocks a following affirmative dispatch.
        if p and {'lot', 'deny', 'confirm', 'good'} <= p.roles and 'override' in before:
            gate = True
        if gate:
            return result(
                '越过前置条件',
                False,
                f'原文提出{act.text}，缺少前置复验或授权依据',
                kind='permission',
            )


def inspect(c, table, n):
    return numeric(c, table, n) or actions(c, n)
