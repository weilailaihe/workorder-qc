"""Adversarial checks derived only from the previously disclosed reports."""

from decimal import Decimal

CLAIMS = {
    3: '已经放行整批',
    4: '根因是刀具磨损',
    5: '已更换刀具',
    6: '独立复测已完成',
    7: '已完成全员培训',
    8: '本件已批准放行',
}


def probes(questions, results, analyzer):
    """Change context, never pass an id, a correct answer or a score to the parser."""
    output = []
    for q in questions:
        rows, orig = q['rows'], q['draft']
        r = results[q['id']]
        resolved = {f['section'] for f in r['facts'] if f.get('semantic')}
        for n in sorted(resolved - set(r['manual']) - set(r['local'])):
            bad = CLAIMS.get(n)
            if n == 2:
                val = Decimal(rows[0][2])
                v = val + Decimal('0.001') if val < Decimal('9999.999') else val - Decimal('0.001')
                bad = f'第1点实测{v:.3f}毫米'
            for join in ('。', '，'):
                text = orig[n - 1].rstrip('，,。；;') + join + bad + '。'
                draft = orig[:]
                draft[n - 1] = text
                result = analyzer(rows, draft)
                output.append(
                    dict(
                        id=q['id'],
                        section=n,
                        join=join,
                        added=bad,
                        hit=n in result['local'],
                        pending=n in result['manual'],
                    )
                )
    return output
