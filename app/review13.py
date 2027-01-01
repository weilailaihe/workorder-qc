"""Typed evidence resolution with audit-preserving fallback for uncovered language."""

from dataclasses import replace
from decimal import Decimal
import review121
from review12 import RISK, OPEN, source_span, summarize
from review106 import prompt, audit_group as core_audit
import frames13, actions13, ref13, speech13
from language12 import clean


def normalized(s):
    text = clean(s).strip('。;:,!?、()').replace(' ', '')
    for turn in ('但', '却', '然而', '而且', '不过'):
        for mark in (',', ';', '。'):
            text = text.replace(mark + turn, turn)
    return text


def match(spans, quote):
    key = normalized(quote)
    if not key:
        return []
    hits = []
    for i, f in enumerate(spans):
        a = normalized(f.c.text)
        if not a or not key.startswith(a):
            continue
        text = f.c.text
        for j in range(i, len(spans)):
            if j > i:
                text += spans[j].c.separator + spans[j].c.text
            t = normalized(text)
            if t == key:
                hits.append(spans[i : j + 1])
                break
            if not key.startswith(t):
                break
    if len(hits) == 1:
        return hits[0]
    if hits and all(f.passed() for h in hits for f in h):
        return [f for h in hits for f in h]
    return []


def certify(f, spans, modes):
    found = match(spans, f['quote'])
    action = False
    if not found or not all(x.passed() for x in found):
        found = match(modes, f['quote'])
        action = True
        if not found or not all(x.passed() for x in found):
            return
    checks = [item for x in found for item in x.checks]
    kinds = {a.kind for a in checks}
    if f['verdict'] == RISK:
        # A partial parse may recognize direction while missing a written-out quantity.
        if f.get('claimedUm') is not None and not any(
            w.value == Decimal(str(f['claimedUm'])) for item in found for w in item.c.words('size')
        ):
            return
        if action:
            if f['field'] not in ('证据范围', '批次或客诉', '执行状态'):
                return
        elif kinds and kinds <= {
            '端点距离',
            '端点状态',
            '越限状态',
            '范围状态',
            '条件变动',
            '指定端点',
            '方向与偏差',
            '平均与中心',
            '同读数组',
        }:
            if f['field'] not in ('区间', '实测', '上限', '下限', '逐点状态', '测点引用', '原表读数'):
                return
        else:
            if f['field'] not in ('实测', '区间', '上限', '下限', '测点引用', '逐点状态', '证据范围'):
                return
            if f['field'] == '证据范围':
                return
            if '实测' == f['field'] and not kinds & {'实测', '端点关系', '逐点配对', '测点比较'}:
                return
            if f['field'] in ('上限', '下限') and not kinds & {
                '端点关系',
                '逐点配对',
                '局部状态',
                '测点比较',
            }:
                return
            if f['field'] in ('区间', '逐点状态') and not kinds & {
                '局部状态',
                '逐点配对',
                '全表状态',
                '端点关系',
            }:
                return
            if f['field'] == '测点引用' and not kinds & {'端点关系', '局部状态', '逐点配对'}:
                return
    scope = tuple(dict.fromkeys(i for a in checks for i in a.ids))
    reason = '；'.join(dict.fromkeys(a.reason for a in checks))
    result = replace(checks[-1], text=f['quote'], ids=scope, reason=reason).serialize(f['section'])
    result['prior'] = f
    return result


def citation_check(rows, line, n, current):
    """Remove only a uniquely quoted example. A residual conflict vetoes demotion."""
    if not any(ch in line for ch in '“「‘') or n == 2:
        return current
    plain = clean(line)
    mentions = speech13.mentions(plain)
    if not mentions or not any(f['verdict'] == RISK for f in current):
        return current
    masked = plain
    for text in mentions:
        if not text or any(ch.isdigit() for ch in text) or plain.count(text) != 1:
            return current
        for left, right in ('“”', '「」', '‘’'):
            masked = masked.replace(left + text + right, '示例文字')
    if masked == plain:
        return current
    check = ['待核实。'] * 8
    check[n - 1] = masked
    if n in review121.analyze(rows, check)['local']:
        return current
    # Quoted claims are not evidence of execution. Preserve their original trace for review.
    return [
        (
            dict(
                f,
                verdict=OPEN,
                prior=f,
                field='引文待核',
                actual='拟写文字或问题内的陈述，未作为执行凭证。需核对原文。',
            )
            if f['verdict'] == RISK
            and f['field'] in ('证据范围', '执行状态', '批次或客诉')
            and any(x in clean(f['quote']) for x in mentions)
            else f
        )
        for f in current
    ]


def verify_readings(line, spans, table, facts):
    """Bind explicit subject/verb/value triples independently from headings and later claims."""
    for part in spans:
        c = part.c
        if c.unresolved or len(c.tokens) < 3 or len(c.ids) != 1:
            continue
        point, verb, value = c.tokens[:3]
        if point.role != 'id' or verb.role not in {'observed', 'predicate'} or value.role != 'size':
            continue
        if verb.text not in {'实测', '实测值', '读数', '为', '测得', '测量值'}:
            continue
        if c.roles & {
            'deny',
            'ask',
            'or',
            'approx',
            'hyp',
            'intent',
            'pending',
            'later',
            'condition',
            'question',
            'range',
            'retest',
            'joint',
            'pair',
            'reference',
        }:
            continue
        if (
            any(w.role in ('gap', 'compare', 'up', 'down') for w in c.tokens[3:4])
            and verb.role == 'predicate'
        ):
            continue
        idx = point.value
        if idx not in table.rows:
            continue
        low, high, actual = table.rows[idx]
        v = value.value
        if v == actual or v != int(v):
            continue
        name = f'M{idx:02}'
        if any(
            x['section'] == 2
            and x['field'] == '实测'
            and x['point'] == name
            and x['verdict'] == RISK
            and str(x.get('claimedUm', '')) == str(v)
            for x in facts
        ):
            continue
        facts.append(
            dict(
                section=2,
                quote=source_span(line, c),
                claim=f'{int(v)} μm',
                point=name,
                scope=[idx],
                field='实测',
                source=f'首检原表第{idx}行',
                actual=f'{actual} μm',
                verdict=RISK,
                claimedUm=str(v),
                actualUm=actual,
                lowerUm=low,
                upperUm=high,
                readingUm=actual,
                authority='direct',
            )
        )


def reconcile(rows, draft, old):
    g = frames13.Grounder(rows)
    facts = []
    for n, line in enumerate(draft, 1):
        current = citation_check(rows, line, n, [x for x in old['facts'] if x['section'] == n])
        spans = g.resolve(line, n) if n in (2, 3, 4, 6) else []
        acts = actions13.resolve(line, n, g.t) if n >= 3 else []
        if n == 2:
            references = ref13.Selector(g.t).run(line)
            for span in spans:
                candidates = match(references, span.c.text)
                explicit = any(
                    f.c.roles & {'head', 'tail', 'follow', 'center', 'beyond'} for f in candidates
                )
                refine = (
                    explicit
                    and all(x.kind in ('局部状态', '实测', '分状态计数') for x in span.checks)
                    and not span.c.roles & {'observed', 'limit', 'high', 'low', 'bound', 'pair'}
                )
                if (not span.checks or refine) and candidates and all(f.passed() for f in candidates):
                    span.checks = [x for f in candidates for x in f.checks]
            additional = references
        else:
            additional = speech13.run(line, n, g.t)
            for span in acts:
                scope = match(additional, span.c.text)
                if (
                    scope
                    and all(a.passed() for a in scope)
                    and (
                        not span.checks or any(x.kind == '引用文字' for t in scope for x in t.checks)
                    )
                ):
                    span.checks = [x for f in scope for x in f.checks]
            if n == 1:
                acts = additional
        for a in acts:
            if not a.checks:
                bound = match(spans, a.c.text)
                if bound and all(x.passed() for x in bound):
                    a.checks = [e for x in bound for e in x.checks]
        alerts = [e for f in spans + acts + additional for e in f.checks if not e.ok and e.active]
        for f in current:
            if f['field'] == '引文待核' or f['verdict'] not in (OPEN, RISK):
                facts.append(f)
                continue
            hit = next((x for x in alerts if normalized(x.text) == normalized(f['quote'])), None)
            if hit:
                if f['verdict'] == OPEN:
                    z = hit.serialize(n)
                    z.update(prior=f, quote=f['quote'])
                    facts.append(z)
                else:
                    facts.append(f)
            else:
                facts.append(certify(f, spans, acts) or f)
        for e in alerts:
            if any(
                f['section'] == n
                and f['verdict'] == RISK
                and normalized(f['quote']) == normalized(e.text)
                for f in facts
            ):
                continue
            item = e.serialize(n)
            for span in spans + acts + additional:
                if span.c.text == e.text:
                    item['quote'] = source_span(line, span.c)
                    break
            facts.append(item)
        if n == 2:
            verify_readings(line, spans, g.t, facts)
    return summarize(old, facts)


def analyze(rows, draft):
    return reconcile(rows, draft, review121.analyze(rows, draft))


def review(rows, draft):
    return analyze(rows, draft)['reasons']


def audit_group(group, call):
    return core_audit(group, call, analyzer=analyze)
