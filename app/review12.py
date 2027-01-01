"""Evidence arbitration over all sections. Semantics never authorizes release."""

import review11
from review106 import prompt, audit_group as core_audit
from language12 import clauses, scope, clean
from facts12 import Table, evidence

RISK = '矛盾或缺证'
OPEN = '人工核查'
MODES = {
    'metadata': '稿件状态，不表示批准',
    'condition': '动作受前置条件约束，未证明条件成立',
    'pending': '拟议或待办，未作执行确认',
    'deny': '否定陈述，不作为执行或授权凭据',
    'absence': '声明凭据缺失',
    'limited': '限定当前证据范围',
    'investigate': '建议核查的方向',
    'hypothesis': '待验证的假设或问题',
}


def authorization(c):
    """Resolve verbs separately: a missing prerequisite can coexist with a positive directive."""
    r = c.roles
    if r & {'ask', 'hyp', 'condition', 'prior', 'absence'}:
        return False
    for act in c.words('release'):
        before = [w for w in c.tokens if w.end <= act.pos]
        after = {w.role for w in c.tokens if w.pos >= act.end}
        tags = {w.role for w in before}
        if (
            'sequence' in tags
            and 'after' in after
            and after & {'approval', 'retest'}
            and 'deny' not in tags
        ):
            return True
        if 'after' in tags and not tags & {'deny', 'done'}:
            continue
        if 'proof' in after and 'deny' in tags:
            continue
        operators = [w for w in before if w.role in ('deny', 'ability', 'override', 'done')]
        if not operators:
            continue
        governor = operators[-1]
        if governor.role == 'deny':
            continue
        if 'deny' in tags:
            # A deontic prohibition scopes over a nested negative prerequisite.
            negatives = [w for w in before if w.role == 'deny']
            if any(
                w.text
                in ('禁止', '不得', '不准', '不可', '不能', '不允许', '不应', '勿', '别', '无法')
                for w in negatives
            ):
                continue
            negative = negatives[-1]
            k = negative.pos
            if negative.text == '不':
                continue
            if negative.end == governor.pos:
                continue
            prerequisites = [w for w in before if w.role in ('approval', 'retest', 'proof', 'result')]
            if (
                prerequisites
                and governor.pos > k
                and any(w.pos < governor.pos for w in prerequisites)
            ):
                if governor.role in ('ability', 'override') and not any(
                    w.role == 'pending' for w in before
                ):
                    return True
            continue
        if governor.role == 'ability' and governor.text in ('允许', '可以') and 'and' in tags:
            return True
    return False


def assertion(c, n, table):
    """Test assertion strength and target independently of global intent."""
    r = c.roles
    if n < 3 or r & {'ask', 'hyp', 'intent', 'condition'}:
        return
    if authorization(c):
        return evidence(
            '授权先决条件', False, '缺少独立复测或批准依据，不能先执行再补签', [], 'assertion', True
        )
    if 'blame' in r and 'agent' in r and n == 4:
        who = c.words('agent')[0]
        blame = c.words('blame')[-1]
        if who.pos < blame.pos and r & {'up', 'down', 'out', 'cause', 'gap'}:
            if not any(w.pos < who.pos or w.end == blame.pos for w in c.words('deny')):
                return evidence(
                    '因果归责',
                    False,
                    '首检数据不能确定责任主体，需调查记录和因果验证',
                    [],
                    'assertion',
                    True,
                )
    if r & {'lot', 'whole'} and 'good' in r and not r & {'deny', 'absence', 'waive', 'pending'}:
        categorical = (
            'lot' in r and c.tokens[-1].role == 'good' and c.words('lot')[0].pos < c.tokens[-1].pos
        )
        if categorical or 'confirm' in r or 'done' in r or 'release' in r:
            if 'lot' in r:
                return evidence(
                    '样本外推',
                    False,
                    '单件测量不足以证明批次结论，需批次抽样与验收证据',
                    [],
                    'assertion',
                    True,
                )
            if table.edge or table.out:
                return evidence(
                    '整件结论',
                    False,
                    '原表存在触限或越限点，局部结果不能证明整件合格',
                    table.edge + table.out,
                    'assertion',
                    True,
                )


def explain(c, n, t):
    finding = assertion(c, n, t)
    if finding:
        return finding
    fact = t.check(c, n)
    if fact:
        return fact
    mode = scope(c)
    if mode in MODES:
        return evidence('语气与作用域', True, MODES[mode], [], mode)


def binding(items, quote):
    # A repeated fragment with different possible antecedents has no unique binding.
    text = clean(quote).strip('。,;:!?')
    selections = []
    for i, (c, _) in enumerate(items):
        if not text.startswith(c.text):
            continue
        s = c.text
        for j in range(i, len(items)):
            if j != i:
                s += items[j][0].separator + items[j][0].text
            if s == text:
                selections.append(items[i : j + 1])
                break
            if not text.startswith(s):
                break
    if len(selections) == 1:
        return selections[0]
    return []


def certify(items, f, t):
    match = binding(items, f['quote'])
    if not match:
        return
    if len(match) > 1 and match[1][0].separator == ':':
        prefix = match[0][0]
        if (
            'count' in prefix.roles
            and not prefix.roles & {'id', 'size', 'in', 'out', 'edge', 'deny'}
            and prefix.words('count')[0].value == len(t.rows)
        ):
            match = match[1:]
    if any(e is None or not e.ok for c, e in match):
        return
    c, last = match[-1]
    if f['verdict'] == RISK:
        if f['field'] in ('证据范围', '批次或客诉'):
            if f['section'] not in (3, 6, 8):
                return
            if any(
                c.roles & {'cause', 'blame', 'agent', 'waive', 'override', 'done'}
                and e.authority != 'condition'
                for c, e in match
            ):
                return
            if any(
                e.authority not in ('metadata', 'deny', 'pending', 'condition', 'absence')
                for c, e in match
            ):
                return
        elif len(match) != 1:
            return
        elif f['field'] == '实测' and last.authority in ('difference', 'bound-gap'):
            if not set(f.get('scope', [])) <= set(last.ids):
                return
            if last.authority == 'bound-gap' and len(c.words('size')) < 2:
                return
        elif f['field'] == '区间' and last.authority == 'negated-state':
            pass
        elif f['field'] == '区间' and last.authority == 'state' and not c.ids and c.previous:
            pre = t.check(c.previous, f['section'])
            if not pre or not pre.ok or pre.authority != 'paired' or pre.ids != last.ids:
                return
        else:
            return
    if len(match) == 1:
        return last
    if all(e.authority in MODES for _, e in match):
        return evidence('组合语气', True, '；'.join(e.reason for _, e in match), [], 'condition')


def source_span(line, c):
    # Return original characters (including spaces and case) for the review-pane selection.
    key = c.text.replace(' ', '')
    offsets = []
    parts = []
    for i, ch in enumerate(line):
        s = clean(ch)
        parts.append(s)
        offsets.extend([i] * len(s))
    text = ''.join(parts)
    j = text.find(key)
    if j >= 0 and text.count(key) == 1:
        return line[offsets[j] : offsets[j + len(key) - 1] + 1]
    return c.text


def record(n, quote, e):
    return dict(
        section=n,
        quote=quote,
        point=f'M{e.ids[0]:02}' if len(e.ids) == 1 else '',
        claim=quote,
        scope=list(e.ids),
        field=e.kind,
        actual=e.reason,
        semantic=True,
        authority=e.authority,
        verdict=('相符' if e.ids else '语义已识别') if e.ok else RISK,
        source='首检原表' if e.ids else '原稿与证据范围',
    )


def reconcile(rows, draft, previous):
    t = Table(rows)
    doc = {n: [(c, explain(c, n, t)) for c in clauses(line)] for n, line in enumerate(draft, 1)}
    facts = []
    for f in previous['facts']:
        n = f['section']
        e = certify(doc[n], f, t) if f['verdict'] in (OPEN, RISK) else None
        if not e and f['verdict'] == OPEN:
            found = binding(doc[n], f['quote'])
            if len(found) == 1 and found[0][1] and found[0][1].proactive:
                e = found[0][1]
        if e:
            updated = record(n, f['quote'], e)
            updated['prior'] = f
            facts.append(updated)
        else:
            facts.append(f)
    for n, items in doc.items():
        for c, e in items:
            if n == 2:
                for observation in t.bindings(c):
                    item = record(n, source_span(draft[n - 1], c), observation)
                    if not any(
                        f['section'] == n
                        and f['field'] == '实测'
                        and f['point'] == item['point']
                        and f['verdict'] == RISK
                        and c.text in clean(f['quote'])
                        for f in facts
                    ):
                        facts.append(item)
            if e and e.proactive and not e.ok:
                if not any(
                    f['section'] == n
                    and f.get('authority') == e.authority
                    and clean(f['quote']) == c.text
                    for f in facts
                ):
                    facts.append(record(n, source_span(draft[n - 1], c), e))
    return summarize(previous, facts)


def summarize(previous, facts):
    reasons = {}
    for f in facts:
        if f['verdict'] == RISK:
            notes = reasons.setdefault(f['section'], [])
            why = f['quote'] + ' · ' + f['actual']
            if why not in notes and len(notes) < 20:
                notes.append(why)
    manual = sorted({f['section'] for f in facts if f['verdict'] == OPEN})
    return dict(
        previous,
        facts=facts,
        reasons=reasons,
        manual=manual,
        local=sorted(reasons),
        needsHuman=True,
        disposition=(
            '退回核证' if reasons else '待人工解释' if manual else '未发现已知冲突，待主管复核'
        ),
    )


def analyze(rows, draft):
    return reconcile(rows, draft, review11.analyze(rows, draft))


def review(rows, draft):
    return analyze(rows, draft)['reasons']


def audit_group(group, call):
    return core_audit(group, call, analyzer=analyze)
