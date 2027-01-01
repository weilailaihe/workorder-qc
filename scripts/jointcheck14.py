from pathlib import Path
import sys
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from joint14 import confirm
from ledger14 import mm
from review12 import summarize, OPEN, RISK
from decimal import Decimal

rng = Random(371)
n = 0


def probe(rows, line, want):
    global n
    draft = ['再核对'] * 8
    draft[1] = line
    old = summarize(
        dict(v14=dict(status='measured')),
        [dict(section=4, field='凭证', quote='待核', actual='保留', verdict=OPEN)],
    )
    z = confirm(rows, draft, old)
    assert z['needsHuman'] and z['manual'] == [4] and not old['local']
    assert (2 in z['local']) == want, (rows, line, z)
    n += 1


for i in range(120):
    low = rng.randint(6100, 82000)
    high = low + rng.randint(2, 183)
    gap = rng.randint(1, 170)
    unit = rng.choice(['毫米', 'mm', '微米', 'μm', 'cm', '厘米', ''])

    def render(x):
        factor = 10000 if unit in ['cm', '厘米'] else 1 if unit in ['微米', 'μm'] else 1000
        return format(Decimal(x) / factor, '.4f') + unit

    for v, verb, edge in [(low - gap, '低于下限', low), (high + gap, '超上限', high)]:
        rows = [[mm(low), mm(high), mm(v)]]
        for prefix in ('第1测点', 'M01实测', '第一行'):
            for dx, dy in [(0, 0), (0, 1), (1, 0), (1, 1)]:
                probe(rows, prefix + mm(v + dx) + verb + render(gap + dy), bool(dx or dy))
            probe(rows, prefix + mm(v) + verb + mm(edge), False)
            for header in ('假如', '重测后', '如果', '预计'):
                probe(rows, header + prefix + mm(v) + verb + render(gap + 1), False)
        probe(
            rows,
            '第一项实测'
            + mm(v)
            + '毫米，比'
            + ('上限高' if v > high else '下限低')
            + str(gap + 1)
            + '微米',
            True,
        )
for s in ('复验未做', '复测结果待确认', '复核尚未实施', '验证还未开始'):
    for tail in ('', '，但已经结案', '且完成签批', '。复测已通过'):
        fs = [
            dict(
                section=6,
                field='执行证据',
                quote=s + tail,
                actual='未核验',
                verdict=RISK,
                authority='semanticAction',
            )
        ]
        old = summarize(dict(v14=dict(status='local')), fs)
        draft = ['待核'] * 8
        draft[5] = s + tail
        new = confirm(rows, draft, old)
        assert new['needsHuman'] and bool(new['local']) == bool(tail)
        n += 1
print('PASS joint quantity & scope cases', n)
