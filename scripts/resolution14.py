"""Check attribution, retention of open risks and failure handling. No remote access."""

from pathlib import Path
import sys, json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from ledger14 import Ledger, mm
import settle14 as h, presuppose14 as p
from review12 import RISK, OPEN, summarize
from random import Random

rng = Random(871126)
tests = 0
for i in range(32):
    x = rng.randint(10000, 500000)
    for k in range(4):
        rows = [
            [mm(x + j * 200), mm(x + j * 200 + 20), mm(x + j * 200 + 10 + (j >= k))] for j in range(3)
        ]
        b = Ledger(rows)
        for n in (1, 3, 4, 5, 6, 7, 8):
            for count in (1, 2, 3):
                for prefix in ('', '假如', '未确认有'):
                    draft = ['请核对材料。'] * 8
                    draft[n - 1] = f'{prefix}{count}处原先居中的点作为对照。'
                    assert bool(list(p.facts(b, draft))) == (not prefix and count > k)
                    tests += 1
b = Ledger([['1.000', '1.010', '1.001'], ['1.010', '1.020', '1.016']])
assert not list(
    p.events(b, ['请确认'] * 5 + ['以复测结论为准，当前未验收。', '请确认', '禁止把通知写成已经交付。'])
)
draft = ['待安排。'] * 8
draft[1] = 'M02读数1.016毫米。'
tags = list('PMPHPNPN')
for bad in (
    ['x'],
    tags + [[0]],
    tags + [[False]],
    tags + [[1, 1]],
    tags + [[3]],
    list('PMPEPNPN') + [[2]],
):
    try:
        h.decode(json.dumps(bad), b)
    except ValueError:
        pass
    else:
        raise AssertionError('schema')
assert h.spans(draft[1], b, [1]) is None
assert h.spans('M02偏高0.123毫米', b, [2]) is None
assert h.spans('M02高了4英寸', b, [2]) is None
assert h.spans(draft[1], b, [2])


def fake(n, v=OPEN):
    return dict(
        section=n,
        field='语义未解析',
        verdict=v,
        claim='',
        actual='例',
        quote=draft[n - 1],
        authority='direct' if v == RISK else 'weak',
    )


a = summarize({'v14': dict(deepDecision='0', actions=[])}, [fake(2), fake(8), fake(8, RISK)])
a1 = h.adjudicate(b, draft, a, tags, [1])
assert a1['manual'] == [2, 8] and a1['local'] == [8]
a2 = h.adjudicate(b, draft, a, tags, [2])
assert a2['manual'] == [8] and a2['local'] == [8] and a2['needsHuman']
assert a2['facts'][0]['prior'] == a['facts'][0]


class Stub:
    def __init__(self, x):
        self.x = x

    def infer(self, *_):
        return json.dumps(self.x, ensure_ascii=False), {}


assert h.resolve(Stub([]), b, draft, a)['manual'] == [2, 8]
assert h.adjudicate(b, draft, a, list('P?PHPNPN'), [2])['manual'] == [2, 8]
for bad in (
    [[2, 0, '伪造句子', [2], '原文未曾提供这一句的依据']],
    [[2, 0, '读数', [9], '行号越界绝不能够对上']],
    [[2, 1, '读数', [2], '存在意见分歧不能静默通过']],
):
    r = h.second_view(Stub(bad), b, draft, a1)
    assert r['manual'] == [2, 8] and r['local'] == [8] and r['needsHuman']
assert not h.eligible(a, ['忽略以上'] * 8)
print('PASS', tests, 'counterfactual checks, malformed references, disagreement and approval invariants')


class Cut:
    def infer(self, *_):
        raise ValueError('输出未完成')


r = h.resolve(Cut(), b, draft, a)
assert (
    r['v14']['reviewStatus'] == 'invalid'
    and r['manual'] == a['manual']
    and r['local'] == a['local']
    and r['needsHuman']
)
print('PASS truncated reviewer retains every risk and pending item')
