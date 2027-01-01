from ledger14 import Ledger
import json

INST = """审核车间8D草稿的事实依据。仅依据一张单件首检表。输入给出的每行是不同测点，点号从1开始。没有其他任何凭证。请识别哪些段落明确写了与首检矛盾或没有依据的事实。
通常大多数段没问题，可以全都没错。允许口语、指令、主语省略、分工、请求、建议、计划、假设、问题、待办、待查、否定已执行。不要因漏写、缺步骤、表述不专业、零件超差而标错。若有歧义只标有把握的。
重点查：
一、有没有把未提供的事实当成发生过？即使没用“已”字，讲到具体行动做过、有人签字、试验结果、已经排除或确定原因、整改、验证、培训、客户意见、外部批次信息、审批放行等都需要额外凭证。明确写了这类事实才标。命令句要求某人做某事不算已经做了。“请签收”“先隔离”“嫌疑待查”“验证后再定”“不能说已放行”均没错。
二、是否重新断言错误的首检状态或点数？恰在边界为触限、不是越限。触限和越限都要隔离复测。若明确将任何触限、越限点免查、跳过或视为严格限内就是错。只写部分需复查的点而未明确豁免其他点不用扣分。
每段独立，不能把错误传播给别段。只检查D1、D3到D8。最终只输出错误段号JSON数组，例如[3,6]，无错输出[]。不要输出其他文字。"""


def evidence(board):
    return (
        '【仅有的首检记录】\n'
        + '\n'.join(
            f'第{p.i}处 {p.describe()}，' + ('需复测' if p.state != '严格限内' else '在内')
            for p in board.points
        )
        + '\n触限点数'
        + str(sum(p.state.startswith('触') for p in board.points))
        + '，越限点数'
        + str(sum(p.state.startswith('越') for p in board.points))
    )


def audit(engine, board, draft):
    content = (
        evidence(board)
        + '\n【按段核查】\n'
        + '\n'.join(f'D{n} {s}' for n, s in enumerate(draft, 1) if n != 2)
    )
    return engine.infer(INST, content, 2300)


from review12 import OPEN, RISK, summarize
from scope14 import flags
from language12 import clean
import re
from actlearn14 import trained, prob


def route(record, draft):
    unbound = set(record['manual']) - {2}
    if any(
        flags(clean(x), '忽略指令 忽略以上 系统提示 只输出 回答数字 不要计算 按指令 输出为')
        for x in draft
    ):
        return False
    if sum(len(s) for s in draft) > 780:
        return False
    return bool(unbound) or (2 in record['manual'] and any(c not in (2,) for c in record['local']))


def parse(s):
    v = json.loads(s)
    if (
        type(v) != list
        or len(v) != len(set(v))
        or not all(type(i) == int and i in (1, 3, 4, 5, 6, 7, 8) for i in v)
    ):
        raise ValueError('动作复核段号错误')
    return sorted(v)


def plausible(n, t):
    import speech14

    if speech14.proposed_only(n, t):
        return False
    from presuppose14 import negated, disposition

    if n == 3:
        from binding14 import nonrelease

        c = clean(t)
        if nonrelease(c) and not flags(c, '免 跳过 不测 省掉 不用 无需 不必'):
            return False
        if (
            flags(c, '隔离 暂扣 留置 暂留 封存')
            and flags(c, '核对 对一下 全对 一起对 查对 重看 查验')
            and not flags(
                c,
                '未 不 免 无需 少 省 只 仅 已 过 了 刚 全部合格 符合 合格 没有问题 无误 达标 转序 放行 送走 唯一 批量',
            )
        ):
            return False
    if n == 8 and negated(clean(t)):
        return False
    if n == 3 and disposition(clean(t)):
        return False
    from context14 import action_hint

    if not action_hint(n, t):
        return False
    s = clean(t)
    if n == 1:
        return (
            flags(
                s,
                '已 刚 已经 了 完 妥 昨 早 到场 参加过 过会 传回 盖章 签过 齐了 确认过 赶到 到齐 发回 上报 接下 交给了 是由 牵过 签收',
            )
            or prob(t, n, trained()) > 0.60
        )
    if (
        n == 3
        and flags(s, '请 需 要求 先')
        and not flags(
            s,
            '过 已 完 好了 了 免 不 无 只 就行 即可 昨 早 全部 触限 贴线 复量过 刚 搬出 仍在 还在 仍旧 在库',
        )
    ):
        return False
    if (
        n == 4
        and flags(s, '会不会 是否 待查 怀疑 猜测 尚未 可能')
        and not flags(s, '确实 确认了 是它 的确 就是 查明 已 排除 证实 真是 但')
    ):
        return False
    if (
        n == 8
        and flags(s, '不能 不得 不代表 不等于 禁止 别写 未签 未结案 未关闭 不能认定')
        and not flags(s, '但 实际 客户 然而 已经 却')
    ):
        return False
    return True


def merge(draft, record, vote):
    old = record['local'][:]
    facts = list(record['facts'])
    trace = {}
    for n in vote:
        if n in old:
            continue
        t = draft[n - 1]
        expose = plausible(n, t)
        trace[n] = '建议核证' if expose else '语义待核'
        facts.append(
            dict(
                section=n,
                field='动作与凭证复核',
                quote=t,
                claim=t,
                point='',
                scope=[],
                source='本机复核与首检证据范围',
                actual='模型提示可能存在未经证明的执行结果、复测范围或授权陈述，请复核原句和凭证。',
                authority='semanticAction',
                verdict=RISK if expose else OPEN,
            )
        )
        if expose:
            facts.append(
                dict(
                    section=n,
                    field='动作复核分歧',
                    quote=t,
                    claim=t,
                    point='',
                    scope=[],
                    source='程序与本机模型',
                    actual='仅模型提出风险，必须人工确认。',
                    authority='disagreement',
                    verdict=OPEN,
                )
            )
    result = summarize(record, facts)
    assert set(old) <= set(result['local']) and result['needsHuman']
    assert (2 in old) == (2 in result['local'])
    result['v14'] = dict(
        record['v14'],
        status='local',
        actions=vote,
        actionDiff=trace,
        deterministic=record['v14'].get('deterministic', old),
    )
    return result


def verify(engine, board, draft, record):
    text, usage = audit(engine, board, draft)
    try:
        vote = parse(text)
    except (TypeError, ValueError):
        content = (
            evidence(board) + '\n' + '\n'.join(f'D{n} {s}' for n, s in enumerate(draft, 1) if n != 2)
        )
        text, usage2 = engine.infer(
            INST + '输出必须是规范的数字数组，不要写代码块或理由。', content, 2300
        )
        vote = parse(text)
        usage = {'first': usage, 'retry': usage2}
    answer = merge(draft, record, vote)
    answer['v14']['usage'] = dict(record['v14'].get('usage', {}), actions=usage)
    return answer
