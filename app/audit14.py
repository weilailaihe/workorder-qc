"""Route evidence independently of model availability."""

from review12 import RISK, OPEN, summarize
from ledger14 import risks
from dispute14 import resolve
from events14 import occurrences
import presuppose14, context14, certificates14, domains14, projection14, matrix14, sets14, scope14, ordinal14, composition14, algebra14, actlearn14
from frames13 import split
from scope14 import flags


def verify_context(f, board, draft):
    if f['verdict'] != RISK:
        return f
    after = resolve(f, board, draft)
    if after['verdict'] != RISK:
        return after
    why = composition14.contextual(board, draft, f)
    if not why:
        return f
    return dict(f, field='基准待确认', actual=why, prior=f, verdict=OPEN)


def extension(board, draft):
    for n in (3, 6):
        for part in scope14.clauses(draft[n - 1]):
            if flags(
                part, '若 待 确认后 不得 可能 假设 才可 再看 是否 疑问 不能 不许 不可 建议 拟 还需'
            ):
                continue
            why = None
            if (
                n == 3
                and flags(part, '免测 免验 不用再测 免重测 免再测')
                and flags(draft[2], '贴线 压线 挨线 触限 压上 压下')
                and any(p.state.startswith('触') for p in board.points)
            ):
                why = '触限点也需复测，请核实豁免对象和理由'
            if (
                n == 6
                and flags(part, '复验后 复测后 重测后 复检后')
                and flags(part, '均 都 全部 再无')
                and flags(part, '合格 没再 未再 不再 达标 恢复')
            ):
                why = '复验结果须另附记录'
            if why:
                yield dict(
                    section=n,
                    field='处置及复验',
                    scope=[],
                    quote=part,
                    point='',
                    source='原始首检记录',
                    claim=part,
                    actual=why,
                    verdict=RISK,
                )


def assess(board, draft, base):
    facts = [matrix14.qualify(board, draft, verify_context(x, board, draft)) for x in base['facts']]
    proofs = [
        *risks(board, draft),
        *sets14.findings(board, draft),
        *scope14.findings(board, draft),
        *ordinal14.findings(board, draft),
        *occurrences(draft),
        *composition14.issues(board, draft),
        *algebra14.findings(board, draft),
        *extension(board, draft),
        *actlearn14.learned(draft),
    ]
    seen = {
        (f['section'], f['quote'], f['field'], f.get('point')) for f in facts if f['verdict'] == RISK
    }
    for item in [matrix14.qualify(board, draft, v) for v in proofs] + list(
        matrix14.relations(board, draft)
    ):
        key = tuple(item[k] for k in ('section', 'quote', 'field', 'point'))
        if key not in seen:
            facts.append(item)
            seen.add(key)
    db = projection14.Index(board)
    facts = [db.gate(f, draft) for f in facts] + list(db.contradict(draft))
    relation = domains14.Relation(board)
    facts = (
        [relation.qualify(x, draft) for x in facts]
        + list(relation.find(domains14.clean(draft[1])))
        + list(relation.events(draft))
    )
    facts.extend(certificates14.certificates(board, draft))
    facts.extend(certificates14.anchored(board, draft))
    facts = [context14.qualify(board, draft, x) for x in facts]
    facts.extend(context14.scoped(board.points, context14.clean(draft[1])))
    for n in (4, 7):
        facts.extend(context14.facts_for_actions(context14.clean(draft[n - 1]), n))
    facts = [presuppose14.restore_scope(f, board, draft) for f in facts]
    facts.extend(presuppose14.facts(board, draft))
    facts.extend(presuppose14.events(board, draft))
    import binding14, typed14

    facts = list(binding14.reconcile(board, draft, facts))
    import speech14

    facts = list(speech14.apply(board, draft, facts))
    import grounded14

    facts = list(grounded14.apply(board, draft, facts))
    result = summarize(base, facts)
    reasons = []
    if 2 in result['manual']:
        reasons.append('未解释的测量关系')
    if set(result['manual']) - {2}:
        reasons.append('未确认的动作或凭证')
    if not any(c.ids for c in split(draft[1])):
        reasons.append('测点需要从上下文确定')
    result['v14'] = dict(
        status='measured',
        verifiedRelations=[v.evidence() for v in grounded14.derived(board, draft[1])],
        arithmetic=[
            w.evidence()
            for w in (*typed14.inspect(board, draft[1]), *typed14.quantities(board, draft[1]))
        ],
        evidence=board.render(draft),
        triggers=reasons,
        prior=base['local'],
        proofs=len(proofs),
        opinions={},
    )
    return result


def advise(answer, draft, suggestions, usage, unavailable=False):
    facts = list(answer['facts'])
    info = answer['v14']
    for section, line in enumerate(draft, 1):
        remarks = [v[section] for v in suggestions.values() if section in v]
        if section in answer['local']:
            continue
        if remarks or (unavailable and section not in answer['manual']):
            reason = (
                '模型给出待核线索，请核对' + '、'.join(dict.fromkeys(remarks)) + '。不作为违规结论。'
                if remarks
                else '本机模型未就绪，须人工核对。'
            )
            facts.append(
                dict(
                    section=section,
                    quote=line,
                    point='',
                    claim=line,
                    field='辅助核查',
                    source='本机复核状态' if unavailable else '本机模型提示',
                    scope=[],
                    verdict=OPEN,
                    authority='advisory',
                    actual=reason,
                )
            )
    result = summarize(answer, facts)
    assert result['local'] == answer['local'] and result['needsHuman']
    result['v14'] = dict(
        info, opinions=suggestions, usage=usage, status='unavailable' if unavailable else 'local'
    )
    return result
