"""Score disclosed history independently from the reviewer; never used by the app."""

import sys
from pathlib import Path
import json
from blind11 import frozen
from replay11 import SCORES


def metrics(items):
    def count(test):
        return sum(bool(test(r)) for r in items)

    return dict(
        reports=len(items),
        pending=count(lambda r: r['manual']),
        extra=count(lambda r: not r['gold'] and not r['risk'] and r['manual']),
        normalHeld=count(lambda r: not r['gold'] and r['manual']),
        strict=count(lambda r: not r['manual'] and r['gold'] == r['risk']),
        exact=count(lambda r: r['gold'] == r['risk']),
        missed=count(lambda r: r['gold'] and not r['risk']),
        falseAlarm=count(lambda r: r['risk'] and not r['gold']),
        pendingSections=sum(len(r['manual']) for r in items),
    )


def acceptance(rounds):
    rows = [r for t in rounds for r in t['rows']]
    m = metrics(rows)
    return m, dict(
        pending=m['pending'] <= 40,
        normal=m['normalHeld'] <= 15,
        strict=m['strict'] >= 760,
        exact=m['exact'] >= 799,
        missed=m['missed'] == 0,
    )


def check(file):
    result = json.loads(Path(file).read_bytes())
    rounds = result['rounds']
    if result['code'] != frozen() or [t['source'] for t in rounds] != SCORES:
        raise ValueError('不是本版四轮冻结回放')
    for t in rounds:
        rows = t['rows']
        if (
            len({r['id'] for r in rows}) != 200
            or len(rows) != 200
            or sum(bool(r['gold']) for r in rows) != 100
        ):
            raise ValueError('题量或标签比例不符')
        for r in rows:
            for key, name in [('manual', '人工核查'), ('risk', '矛盾或缺证')]:
                if sorted({f['section'] for f in r['facts'] if f['verdict'] == name}) != r[key]:
                    raise ValueError('报告与逐句证据不一致')
    probes = [z for t in rounds for z in t['mutations']]
    reverse = [z for t in rounds for z in t['reverse']]
    if len(reverse) < 178 or not all(v['hit'] for v in reverse):
        raise ValueError('反向变异存在未拦截项或覆盖数量下降')
    metrics_all, goals = acceptance(rounds)
    # A section with a previous independent objection must not be removed.
    if any(not set(r['baseRisk']) <= set(r['risk']) for t in rounds for r in t['rows']):
        raise ValueError('原有风险段丢失')
    print(
        json.dumps(
            dict(
                total=metrics_all,
                byRound=[metrics(t['rows']) for t in rounds],
                acceptance=goals,
                reverse=len(reverse),
                variants=sum(v['hit'] for v in probes),
            ),
            ensure_ascii=False,
        )
    )
    if metrics_all['falseAlarm']+metrics_all['extra']>15:
        raise ValueError('正常稿误报与额外待核合计超过15份')
    if not all(goals.values()) or len(probes) != 1922 or not all(v['hit'] for v in probes):
        raise SystemExit(1)


if __name__ == '__main__':
    check(sys.argv[1])
