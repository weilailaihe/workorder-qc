"""Offline invariants for evidence clauses and measurement-only preview."""

from random import Random
from pathlib import Path
from collections import Counter
import sys, copy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from clauses14 import verify, first_pass
from review12 import summarize, RISK, OPEN
from ledger14 import mm

rng = Random(54895)
C = Counter()
rows = [['3.120', '3.150', '3.150'], ['3.120', '3.150', '3.147']]


def trial(n, c, expect, kind, table=rows, fake=False):
    draft = ['再核对'] * 8
    draft[n - 1] = c
    fs = [
        dict(
            section=1,
            field='不可达',
            quote='保留',
            actual='仍需检查',
            verdict=OPEN,
            authority='disagreement',
        )
    ]
    if fake:
        fs.append(
            dict(
                section=n,
                field='执行状态核证',
                quote=c,
                actual='需凭证',
                verdict=RISK,
                authority='speech',
            )
        )
    prev = summarize(dict(v14=dict(status='measured')), fs)
    clone = copy.deepcopy(prev)
    z = verify(table, draft, prev)
    assert z['needsHuman'] and prev == clone and z['manual'] == [1]
    assert (n in z['local']) == expect, (c, z)
    C[kind] += 1


for i in range(100):
    actor = rng.choice(['我', '值班员', '检验员', '同组师傅'])
    v = rng.choice(['取走', '搬出', '移除', '撤回', '移走', '退回', '撤下'])
    s = actor + rng.choice(['亲手', '亲自']) + '从线边' + v + '的'
    trial(3, '单据没有签，但' + s, True, 'witness')
    trial(3, '封条还没贴，工件是' + s, True, 'scope')
    d = rng.choice(['标准', '指导书', '管理办法', '规程', '操作卡']) + rng.choice(
        ['已启用', '已发布', '生效并抽验过', '实施且检查完毕', '修订后已生效']
    )
    trial(7, d, True, 'document')
    for m in (
        '如果',
        '或许',
        '假设',
        '不能说',
        '无法确认',
        '听说',
        '是否',
        '没有证据表明',
        '例如',
        '计划',
    ):
        trial(7, m + d, False, 'blocked')
        trial(3, m + s, False, 'blocked')
    boundary = rng.choice(['触边', '贴边', '触限', '压线', '碰线', '到限'])
    req = rng.choice(['重测', '复验', '重读', '回测', '复测'])
    waiver = (
        boundary + '的点' + rng.choice(['免', '不必', '不用', '无需', '省去', '可免', '跳过']) + req
    )
    trial(3, waiver, True, 'waiver')
    trial(3, waiver, False, 'empty', rows[1:])
    trial(3, '如果' + waiver, False, 'hypothesis')
    trial(3, boundary + '的点不得免' + req, False, 'prohibition')
    m = (
        rng.choice(['松', '变形', '偏移', '磨损', '超限', '偏', '卡住'])
        + '了'
        + rng.choice(['就', '可以', '应当', '再'])
        + rng.choice(['修正', '校准', '重新装', '重设', '紧固', '换', '调整'])
    )
    trial(5, m, False, 'plan', fake=True)
    trial(5, m + '，我亲手换过了', True, 'compound', fake=True)
    trial(5, '应检查是否' + m, True, 'partial', fake=True)
    x = rng.randint(2000, 80000)
    a = rng.randint(3, 30) * 10
    b = rng.randint(1, a - 1)
    k = rng.randint(1, 9)
    gap = a * (10 + k) // 10
    vals = [-gap, a, -b, gap, -a, b]
    for delta in [0, 1]:
        rr = [[mm(x - a), mm(x + a), mm(x + p)] for p in vals]
        t = (
            '一四越界，二五贴边，三六在内。各组平均值一致，最大组跨度比触限组大'
            + str(k)
            + '成，最小组间距为'
            + str(b * 2 + delta)
            + '微米。'
        )
        trial(2, t, bool(delta), 'group', rr)
        rr[0][2] = mm(x - gap + 1)
        trial(2, t, True, 'counterfactual', rr)
    x = first_pass(rr)
    assert (
        x['needsHuman']
        and x['phase'] == 'measurements'
        and sum(z['retest'] for z in x['checks']) == 4
    )
    C['preview'] += 1
print('PASS clause invariants', sum(C.values()), dict(C))
