"""Compositional challenges, exact mathematical oracle, never uses stored reports."""

from pathlib import Path
import sys, random

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from ledger14 import Ledger, mm
from review12 import OPEN, RISK
import speech14 as acts, grounded14 as g
from fractions import Fraction as F
from language12 import clean
from collections import Counter

rng = random.Random(1919)
tests = Counter()


def insist(test, key, case):
    if not test:
        raise AssertionError((key, case))
    tests[key] += 1


for n, verb in [
    (1, '点收'),
    (1, '交接'),
    (3, '隔离'),
    (4, '证实'),
    (5, '修正'),
    (6, '复查'),
    (7, '培训'),
    (8, '签收'),
]:
    for person in ('甲班', '首检员', '现场主管', '三号位技师', '返修工', '线长'):
        for aspect, expected in [
            ('于昨晚共同V了首件', True),
            ('已V', True),
            ('刚刚V了这张单', True),
            ('要等V完成后再确认', False),
            ('有没有V过', False),
            ('建议V', False),
            ('尚未V', False),
            ('若V了再上报', False),
            ('V完成前先保留', False),
            ('不是说V了这批', False),
            ('V了再登记', False),
            ('计划V', False),
        ]:
            c = person + aspect.replace('V', verb)
            insist(bool(list(acts.completed(n, c))) == expected, 'aspect', c)
for k in range(96):
    offsets = [rng.choice([-1, 0, 1, 2, 8, 9]) for _ in range(4)]
    lows = [rng.randint(1200, 145000) for _ in range(4)]
    rows = [[mm(lo), mm(lo + 8), mm(lo + x)] for lo, x in zip(lows, offsets)]
    b = Ledger(rows)
    for i in range(1, 5):
        must = any(x <= 0 or x >= 8 for j, x in enumerate(offsets, 1) if j != i)
        for pattern, detect in [
            ('需要复测的只有M', True),
            ('只需对M复量', True),
            ('仅对M复验', True),
            ('应复核项仅限于M', True),
            ('先对M复验', False),
            ('请安排M复测', False),
            ('只有M需要复量吗', False),
            ('不能只对M复查', False),
            ('并非只有M需复检', False),
            ('优先对M复验', False),
            ('请只对M复量，其他项另查', False),
            ('M是否要复测', False),
        ]:
            s = pattern.replace('M', 'M0' + str(i))
            insist(
                bool(list(acts.exclusive(b.points, clean(s)))) == (must and detect),
                'coverage',
                (s, offsets),
            )
        for a, label in ((abs(offsets[i - 1]), '下'), (abs(8 - offsets[i - 1]), '上')):
            for err in (0, 1):
                for fmt in (
                    f'第{i}行距{label}沿',
                    f'M0{i}读数{mm(lows[i-1]+offsets[i-1])}毫米，离{label}边',
                ):
                    s = fmt + str(a + err) + '微米'
                    ws = list(g.derived(b, s))
                    insist(
                        len(ws) == 1 and ws[0].matches() == (not err) and ws[0].points[0].i == i,
                        'anchor',
                        (s, ws),
                    )
                if i > 1:
                    s = f'第{i-1}笔已登记，往下一处离{label}限{a+err}微米'
                    ws = list(g.derived(b, s))
                    insist(
                        len(ws) == 1 and ws[0].matches() == (not err) and ws[0].points[0].i == i,
                        'relative',
                        (s, ws),
                    )
        if len(set(abs(8 - x) for x in offsets)) == 4:
            s = f'M0{i}读数另列。全表中它最靠近本行上限'
            ws = list(g.derived(b, s))
            insist(
                len(ws) == 1
                and ws[0].matches() == (abs(offsets[i - 1] - 8) == min(abs(8 - x) for x in offsets)),
                'rank',
                (s, ws),
            )
    delta = F(offsets[1] + offsets[3] - offsets[0] - offsets[2], 2)
    for err in (0, 1):
        s = (
            '实测减本行下限取平均，偶数行比奇数行'
            + ('多' if delta >= 0 else '少')
            + str(float(abs(delta) + err))
            + '微米'
        )
        ws = list(g.derived(b, s))
        insist(len(ws) == 1 and ws[0].matches() == (not err), 'parity', (s, ws, offsets))
    for s in (
        'M01当时复量过，不能说比上限少十微米',
        '如果第一项距上限四微米',
        '仅仅是说靠近上界',
        '末位还差几微米？',
        '下次再量再看差值',
        '第1行和第3行距上沿六微米',
    ):
        insist(not list(g.derived(b, s)), 'unknown', s)
print('PASS', sum(tests.values()), 'independent oracle checks', dict(tests))

import review14, action14, interactive14, panel14, focus14
import json
from threading import Lock, Barrier
from copy import deepcopy

Q = [['3.500', '3.550', '3.550'], ['2.000', '2.040', '2.042']]
D = [
    '巡检员到岗再确认。',
    '第一项刚巧踩线，后一处偏大两个微米。',
    '工件留在架边，等确认。',
    '先看夹头有没有偏。',
    '调整方案待定。',
    '换量具再查。',
    '看要不要补课。',
    '未签。',
]


class Engine:
    def __init__(self, barrier=None, broken=None):
        self.barrier = barrier
        self.runs = 0
        self.seen = set()
        self.mu = Lock()
        self.broken = broken

    def start(self):
        pass

    def infer(self, system, content, limit):
        stage = (
            'actions'
            if system.startswith(action14.INST)
            else (
                'panel'
                if system.startswith(panel14.PROMPT)
                else 'focus' if system.startswith(focus14.FOCUS) else 'math'
            )
        )
        with self.mu:
            self.runs += 1
            first = stage not in self.seen
            self.seen.add(stage)
        if first and self.barrier and stage != 'focus':
            self.barrier.wait(4)
        if stage == self.broken:
            raise RuntimeError(stage)
        if stage == 'actions':
            return '[7]', {}
        if stage == 'panel':
            return json.dumps(list('PMPUPPPN') + [[1, 2]]), {}
        if stage == 'focus':
            import re

            return (
                json.dumps(
                    {
                        k: [
                            int(k == '7'),
                            quote,
                            [1, 2] if k == '2' else [],
                            (
                                '本段涉及的动作缺少独立记录。'
                                if k == '7'
                                else '这是建议或对原表测点的说明。'
                            ),
                        ]
                        for k, quote in re.findall(r'(?m)^D([1-8]) (.*)', content)
                    }
                ),
                {},
            )
        return '0', {}


serial = review14.evaluate(Q, D, Engine())
barr = Barrier(3)
test = Engine(barr)
parallel = review14.evaluate(Q, D, test, False)
assert parallel['v14']['status'] == 'local' and parallel['v14']['parallelViews'] == 3, test.seen
for key in ('local', 'manual', 'facts', 'needsHuman', 'disposition'):
    assert serial[key] == parallel[key], key
failed = review14.evaluate(Q, D, Engine(broken='math'), False)
assert failed['v14']['status'] == 'unavailable' and 7 in failed['local'] and failed['needsHuman']
assert failed['manual']
timer = [1]
store = interactive14.Memo(300, 2, lambda: timer[0])
engine = Engine()


def call(q=Q, d=D, k=1, new=False, server=engine):
    return store.invoke(review14.evaluate, server, q, d, ('workorder', k), new)


def fresh(**kwargs):
    answer = call(**kwargs)
    assert not answer['v14']['reused']
    return answer


x = fresh()
x['local'].append(99)
timer[0] += 1
before = engine.runs
a = call()
assert (
    99 not in a['local'] and a['v14']['reused'] and engine.runs == before and a['v14']['ageSeconds'] == 1
)
fresh(k=2)
fresh(new=True)
timer[0] += 300
fresh()
T = deepcopy(D)
T[-1] = '请复核。'
fresh(d=T)
V = deepcopy(Q)
V[1][2] = '2.045'
fresh(q=V)
fresh(k=2)
fresh(server=Engine())
broken = Engine(broken='actions')
fresh(server=broken)
fresh(server=broken)
store.clear()
assert not store.items
print(
    'PASS independent concurrent requests, ordered decisions, partial failure, no mutation on reuse, TTL, capacity, engine and revision isolation'
)

import speech14

for i in range(120):
    lo = rng.randint(1001, 99900)
    rows = [[mm(lo), mm(lo + 40), mm(lo + 1)], [mm(lo + 80), mm(lo + 120), mm(lo + 120)]]
    b = Ledger(rows)
    for j in (1, 2):
        for index in (1, 2):
            for status in ('限内', '触上限', '超上限0.003', '高于上限', ''):
                st = f'第{j}点{rows[index-1][2]}{status}'
                w = list(g.explicit(b, st))
                assert len(w) == 1 and w[0].matches() == (j == index)
                for prefix in ('如果', '重新排序，', '请勿写成', '例如'):
                    assert not list(g.explicit(b, prefix + st))
    for v in ('未实施', '尚未开始', '待再确认', '未更换', '未调整', '已安排'):
        assert speech14.proposed_only(5, '建议检修，' + v)
        assert not speech14.proposed_only(5, '已更换齿轮，' + v)
print(
    'PASS 12000 checks on named readings, row swaps and nonliteral references, 1440 plan vs completion distinctions'
)
