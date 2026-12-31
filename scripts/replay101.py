"""Post-disclosure re-evaluation. This script never creates a blind submission."""

import csv
import sys
from pathlib import Path
import blind101 as protocol


def run(src, dest):
    protocol.guarded()
    digest = protocol.frozen()
    questions, hashes = protocol.sets(src / '题干', False)
    orig_commit = (src / 'commit.json').read_bytes()
    assert (
        protocol.digest(orig_commit)
        == '429ddc26b639aadfd107e042dc54a51efda84aff58d79ff5524061fa45ac0601'
    )
    assert hashes == protocol.load(orig_commit)['questions']
    from review101 import analyze

    # No label or earlier prediction is passed to the engine.
    decisions = {x['id']: analyze(x['rows'], x['draft']) for x in questions}
    raw = (src / 'score.json').read_bytes()
    assert protocol.digest(raw) == 'b846ebb8ddb81331037c05074e42242c98b074034e9dfe0c0e52a8fea103c545'
    before = protocol.load(raw)
    assert protocol.digest((src / 'predictions.json').read_bytes()) == before['prediction']
    reference = {x['id']: x for x in before['rows']}
    assert reference.keys() == decisions.keys() and len(reference) == 200
    result = []
    for item in questions:
        key = item['id']
        prev = reference[key]
        now = decisions[key]
        gold = prev['gold']
        risk = now['local']
        issues = [f for f in now['facts'] if f['verdict'] == '矛盾或缺证']
        assert sorted(set(f['section'] for f in issues)) == risk
        result.append(
            dict(
                id=key,
                gold=gold,
                first=prev['risk'],
                firstManual=prev['manual'],
                risk=risk,
                manual=now['manual'],
                exact=risk == gold,
                strictExact=risk == gold and not now['manual'],
                facts=now['facts'],
            )
        )

    def total(test):
        return sum(bool(test(d['gold'], d['risk'], d['manual'])) for d in result)

    stats = dict(
        reports=len(result),
        exact=total(lambda g, p, m: g == p),
        strict=total(lambda g, p, m: g == p and not m),
        manual=total(lambda g, p, m: m),
        D2=total(lambda g, p, m: 2 in g and 2 in p),
        D2total=total(lambda g, p, m: 2 in g),
        FN=total(lambda g, p, m: g and not p),
        FP=total(lambda g, p, m: not g and p),
        wrongOnly=total(lambda g, p, m: g and p and not set(g) & set(p)),
    )
    print('Known cases only', stats)
    dest.mkdir(parents=True, exist_ok=True)
    protocol.seal(
        dest / 'replay101.json',
        protocol.packed(
            dict(kind='已见题回放', code=digest, source=protocol.digest(raw), counts=stats, rows=result)
        ),
    )

    def tags(values):
        return '、'.join(f'D{n}' for n in values) or '无'

    with (dest / '200份已见题回放.csv').open('x', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(
            [
                '题号',
                '原参考段',
                '首轮风险段',
                '回放风险段',
                '回放待解释',
                '回放严格匹配',
                '回放风险依据',
                '保留人工核查原因',
            ]
        )
        for row in result:

            def why(verdict):
                return '；'.join(
                    dict.fromkeys(
                        'D' + str(z['section']) + ' ' + z['point'] + ' ' + z['actual']
                        for z in row['facts']
                        if z['verdict'] == verdict
                    )
                )

            w.writerow(
                [
                    row['id'],
                    tags(row['gold']),
                    tags(row['first']),
                    tags(row['risk']),
                    tags(row['manual']),
                    int(row['strictExact']),
                    why('矛盾或缺证'),
                    why('人工核查'),
                ]
            )


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit('python scripts/replay101.py <首轮目录> <结果目录>')
    run(Path(sys.argv[1]), Path(sys.argv[2]))
