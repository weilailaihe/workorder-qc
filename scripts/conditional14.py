"""Two-route test, no live model requests and no network."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from certificates14 import controls
import review14, action14, fusion14
from ledger14 import Ledger, mm
from review12 import RISK, OPEN
from random import Random


class Local:
    def __init__(self):
        self.jobs = []

    def start(self):
        pass

    def infer(self, system, content, limit):
        ac = system == action14.INST
        self.jobs.append('act' if ac else 'meas')
        return ('[4]' if ac else '0'), {}


P = [['30.010', '30.020', '30.020'], ['20.000', '20.020', '20.010']]
draft = [
    '由检验员记录。',
    '头一行碰线，下一行还在里面。',
    '工件留在架边，等确认。',
    '先看夹头有没有偏。',
    '纠正方案要商量。',
    '再验待安排。',
    '看要不要补课。',
    '未签。',
]
s = Local()
z = review14.evaluate(P, draft, s)
assert 'act' in s.jobs and 4 in z['local'] and z['needsHuman']
assert not action14.plausible(1, '检验员负责量测。')
for t in ('[2]', '[1,1]', '[true]', '[0]', '[9]', '["5"]', '4', '{}', '[8,1.0]'):
    try:
        action14.parse(t)
    except (ValueError, TypeError):
        continue
    raise AssertionError(t)
rng = Random(4286)
n = 0
for j in range(40):
    x = rng.randrange(1000, 900000)
    for y in (x - 1, x, x + 1, x + 10, x + 11):
        rows = [[mm(x), mm(x + 10), mm(y)], ['3.000', '3.010', '3.009']]
        b = Ledger(rows)
        for lead in ('第一处', 'M01', '首行'):
            for c, hit in [
                ('免复测', True),
                ('不可免复测', False),
                ('是否免复测', False),
                ('需要复测', False),
            ]:
                assert bool(list(controls(b.points, lead + c))) == (hit and y != x + 1), (lead, c, y - x)
                n += 1
print('PASS', n, 'containment, schema, authority and dual-route controls')
