"""Counterfactuals for the final post-verification layer, no question file access."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
import supplement14 as k
from ledger14 import Ledger, mm
from review12 import summarize, RISK, OPEN
from random import Random
from collections import Counter

rng = Random(701)
N = Counter()


def verify(rows, draft, n, bad, name):
    rec = summarize(
        {'v14': dict(status='measured')},
        [dict(section=4, quote='未知', field='复核状态', verdict=OPEN, actual='未决')],
    )
    out = k.refine(rows, draft, rec)
    assert (n in out['local']) == bad, (rows, draft, bad, out['local'])
    assert out['needsHuman'] and out['manual'] == [4] and rec['local'] == []
    N[name] += 1


for j in range(64):
    x = rng.randint(1100, 40500)
    hits = [rng.choice([0, 1, 2, 8, 9]) for i in range(6)]
    rows = [[mm(x + i * 20), mm(x + i * 20 + 8), mm(x + i * 20 + u)] for i, u in enumerate(hits)]
    m = [u in (0, 8, 9) for u in hits]
    for i in range(1, 7):
        d = ['待核实'] * 8
        d[1] = f'第{i}项正好在中心。'
        verify(rows, d, 2, hits[i - 1] != 4, 'center')
        d[1] = f'第{i}项在限内。'
        verify(rows, d, 2, m[i - 1], 'strict')
        d[1] = f'如果第{i}项在限内。'
        verify(rows, d, 2, False, 'conditional')
        d[1] = f'第{i}项距下限尚有一段距离。'
        verify(rows, d, 2, False, 'vague')
        r = [a[:] for a in rows]
        r[i - 1][2] = mm(x + (i - 1) * 20 + 4)
        d[2] = f'第{i}项正好在中值，留作参照。'
        verify(r, d, 3, False, 'direct')
        d[1] = f'第{i}项超上限一微米。'
        verify(rows, d, 2, hits[i - 1] != 9, 'delta')
    for n in [1, 2, 3, 4, 5, 6]:
        draft = ['待核实'] * 8
        draft[2] = f'{n}处碰上线的先隔离。'
        verify(rows, draft, 3, n > hits.count(8), 'count')
    draft = ['前后各三处分别复核。', '两组必须复量的数量相同。'] + ['待核实'] * 6
    verify(rows, draft, 2, sum(m[:3]) != sum(m[3:]), 'cross')
    draft[0] = '逐笔记录。'
    verify(rows, draft, 2, False, 'no-group')
    rows2 = [[mm(x), mm(x + 50), mm(x + e)] for e in [3, 43, 7, 47]]
    draft[1] = '第一二项为一对，第三四项为一对。每对的实测差占带宽的八成。'
    verify(rows2, draft, 2, False, 'ratio')
    rows2[0][2] = mm(x + 4)
    verify(rows2, draft, 2, True, 'ratio')
for t in (
    '若第一项正好在中点',
    '假设第一行正好在中值',
    '是否第一项正好在中点',
    '建议以后再复核中心位置',
    '不能直接认为第一行居中',
    '没有依据认为处于中间位置',
):
    verify(rows, ['待核实', t] + ['待核实'] * 6, 2, False, 'uncertain')
print('PASS', sum(N.values()), dict(N))
