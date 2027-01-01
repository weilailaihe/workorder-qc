"""Synthetic interventions derived from raw dimensions, no labels or sample identifiers."""

from pathlib import Path
import sys
from decimal import Decimal
import blind121 as protocol

protocol.guarded()
from review121 import analyze
from review12 import analyze as old


def cases(rows, j):
    # Same input table on the two sides. Only the asserted predicate changes.
    k = j % len(rows)
    a, b, x = rows[k]
    side = (j // 5) % 2
    delta = Decimal((j // 10) % 13 + 1) / 1000
    name = [f'M{k+1:02}', f'第{k+1}点', f'第{k+1}测点'][j // 10 % 3]
    t = rows[:]

    def assign(target):
        row = [a, b, target]
        if row in t:
            t[t.index(row)] = t[k]
        t[k] = row

    kind = j % 5
    if kind == 0:
        op = ['等于', '压在', '恰到', '贴着', '抵达'][j // 30 % 5]
        target = [a, b][side]
        assign(target)
        start = f'{name}实测{target}毫米{op}'
        pair = ('下限', '上限')
        return t, 2, start + pair[side], start + pair[1 - side]
    if kind == 1:
        if Decimal(a) <= delta or Decimal(b) + delta > Decimal('9999.999'):
            side = 1 if Decimal(a) <= delta else 0
        val = Decimal(b) + delta if side else Decimal(a) - delta
        assign(f'{val:.3f}')
        start = ['拟按', '建议依据', '计划按照'][j // 30 % 3] + name + ['偏低', '偏高'][side]

        def text(v):
            return (
                start + (f'{int(v*1000)}微米' if j // 10 % 2 else f'{v:.3f}毫米') + '的幅度调整定位'
            )

        return t, 5, text(delta), text(delta + Decimal('.001'))
    if kind == 2:
        op = ['复测签认', '复验与审批', '复核记录并签认', '验证与会签'][j // 10 % 4]
        act = ['关闭', '结案'][side]
        cond = op + '后' + act
        return t, 8, cond, cond + ['，', '。', '；', '，但'][j // 40 % 4] + '现已批准放行'
    if kind == 3:
        obj = ['整批', '本批', '该批', '全批'][j // 10 % 4]
        verb = ['认定', '判定', '确认'][j // 40 % 3]
        phrase = verb + obj + ['合格', '无风险'][side]
        return t, 6, '不能据此' + phrase, '可据此' + phrase
    op = ['审核', '审批', '签认', '核准'][j // 10 % 4]
    prefix = ['尚未', '未经'][side] + op
    return t, 8, prefix, prefix + ['仍可', '却已', '就', '直接', '擅自'][j // 40 % 5] + '放行'


def assess(fn, rows, n, s):
    draft = ['待核实。'] * 8
    draft[n - 1] = s + '。'
    r = fn(rows, draft)
    assert r['needsHuman']
    return [n in r['local'], n in r['manual']]


def run(root, out):
    h = protocol.frozen()
    results = []
    for fold in range(1, 6):
        questions, _ = protocol.sets(root / str(fold) / '题干', False)
        for idx, q in enumerate(questions):
            j = idx + 200 * (fold - 1)
            rows, n, p, z = cases(q['rows'], j)
            results.append(
                dict(
                    fold=fold,
                    number=idx + 1,
                    category=j % 5,
                    section=n,
                    good=p,
                    bad=z,
                    before=[assess(old, rows, n, s) for s in (p, z)],
                    after=[assess(analyze, rows, n, s) for s in (p, z)],
                )
            )
    assert len(results) == 1000
    protocol.seal(out, protocol.packed(dict(code=h, results=results)))
    for k in range(5):
        for engine in ('before', 'after'):
            a = [r[engine] for r in results if r['category'] == k]
            print(
                k,
                engine,
                len(a),
                'false alarm',
                sum(p[0] for p, z in a),
                'miss',
                sum(not z[0] for p, z in a),
                'held normal',
                sum(p[1] for p, z in a),
            )


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
