"""Reconcile only explicitly scoped findings. Keep all other objections intact."""

import review12
from review106 import prompt, audit_group as core_audit
from review12 import RISK, OPEN, record, source_span, summarize
from language12 import clean
from facts12 import Table
from relations121 import inspect, parse


def applies(f, c, e):
    if clean(f['quote']).strip('。;,:!?') != c.text:
        return False
    if f['verdict'] == OPEN:
        return not e.ok or e.authority in (
            'property',
            'ordering',
            'aggregate',
            'extreme',
            'distance',
            'restriction',
            'disclaimer',
        )
    if e.authority == 'disclaimer':
        return f['field'] == '批次或客诉'
    if e.authority == 'distance':
        if f['field'] != '实测' or len(c.words('size')) != 1:
            return False
        if c.roles - {'id', 'predicate', 'text', 'hi', 'lo', 'gap', 'size', 'time', 'eq'}:
            return False
        if any(w.text not in ' 的' for w in c.words('text')):
            return False
    elif e.authority != 'property' or f['field'] not in ('实测', '区间'):
        return False
    return tuple(f.get('scope', [])) == e.ids and f['point'] == f'M{e.ids[0]:02}'


def analyze(rows, draft):
    previous = review12.analyze(rows, draft)
    table = Table(rows)
    facts = previous['facts'][:]
    for n, line in enumerate(draft, 1):
        if n == 1:
            continue
        clauses = parse(line)
        for c in clauses:
            e = inspect(c, table, n)
            if e is None:
                continue
            item = record(n, source_span(line, c), e)
            same = [f for f in facts if f['section'] == n]
            matched = (
                [f for f in same if applies(f, c, e)]
                if sum(x.text == c.text for x in clauses) == 1
                else []
            )
            if matched:
                item['prior'] = next((f for f in matched if f['verdict'] == RISK), matched[0])
                item['replaced'] = matched
                facts = [f for f in facts if f not in matched]
            elif any(
                f['verdict'] == RISK and clean(f['quote']).strip('。;,:!?') == c.text for f in same
            ):
                continue
            facts.append(item)
    return summarize(previous, facts)


def review(rows, draft):
    return analyze(rows, draft)['reasons']


def audit_group(group, call):
    return core_audit(group, call, analyzer=analyze)
