"""Known-data regression only. Do not run on a pending blind set."""

import sys
from pathlib import Path
import blind13 as protocol

protocol.guarded()
from review13 import analyze
from review121 import analyze as previous
from reverse11 import probes as reverse_tests

import re
from decimal import Decimal


def perturb(q):
    # Only explicit ordinal followed by its own exact mm reading. No answer inference from IDs.
    rx = re.compile(
        r'(?:[Mm]0*(\d{1,2})|第(\d{1,2})(?:测点|点|行|处)|(\d{1,2})号点?)\s*(?:实测|为|读数|是|测得|:|：|值|尺寸|实际值|\s)*?(\d+\.\d{3})(?!\d)(?=\s*(?:毫米|[mM][mM]|[，,。；;、]|$|触|低于|限内|超|越|在|等于|高于))'
    )
    for m in rx.finditer(q['draft'][1]):
        i = int(m[1] or m[2] or m[3])
        if not 1 <= i <= len(q['rows']) or q['rows'][i - 1][2] != m[4]:
            continue
        x = Decimal(m[4])
        if x <= Decimal('0.001') or x >= Decimal('9999.999'):
            continue
        for sign in (-1, 1):
            d = q['draft'][:]
            d[1] = d[1][: m.start(4)] + format(x + sign * Decimal('.001'), '.3f') + d[1][m.end(4) :]
            yield i, d


def mutate(qs, by_id, analyze):
    rows = []
    for q in qs:
        if 2 in by_id[q['id']]['gold']:
            continue
        for i, d in perturb(q):
            r = analyze(q['rows'], d)
            hit = any(
                f['section'] == 2
                and f['field'] == '实测'
                and f['point'] == f'M{i:02}'
                and f['verdict'] == '矛盾或缺证'
                for f in r['facts']
            )
            rows.append(dict(id=q['id'], point=i, hit=hit, claim=d[1], manual=2 in r['manual']))
    return rows


SCORES = [
    'b846ebb8ddb81331037c05074e42242c98b074034e9dfe0c0e52a8fea103c545',
    'c5610ea536345f2b7caa9468718466bdec3c8ec9fcf5e17886a214f33fc77efe',
    'c6e96537b5d327516f69a8f46215accebe548d6d5c87c7e99dda7aa38136d0d1',
    '7b77c5bf9bf9f1cef3dd1ebe600e67ac6c30ce77b6cf31b898a87a38c27c39e3',
    'be138db3e0b0a49cbe8cd0e9bfc795b96696db6d9bd7798aed9c3025a397a677',
    'be3575feb1e893cbfefd6ff7590e3ea7abf83ff47da735afd51dd8b6f2cee3c6',
]


def replay(source, expected):
    raw = (source / 'score.json').read_bytes()
    assert protocol.digest(raw) == expected
    score = protocol.load(raw)
    commit = (source / 'commit.json').read_bytes()
    assert protocol.digest(commit) == score['commit']
    questions, hashes = protocol.sets(source / '题干', False)
    assert hashes == protocol.load(commit)['questions']
    assert protocol.digest((source / 'predictions.json').read_bytes()) == score['prediction']
    results = {q['id']: analyze(q['rows'], q['draft']) for q in questions}
    ref = {r['id']: r for r in score['rows']}
    assert set(results) == set(ref)
    rows = []
    for q in questions:
        k = q['id']
        a = results[k]
        base = previous(q['rows'], q['draft'])
        r = ref[k]
        assert a['needsHuman']
        for f in a['facts']:
            if f.get('readingUm') is not None:
                i = int(f['point'][1:]) - 1
                assert [int(Decimal(x) * 1000) for x in q['rows'][i]] == [
                    f['lowerUm'],
                    f['upperUm'],
                    f['readingUm'],
                ]
                if 'referencePoint' in f and 'deltaUm' in f:
                    j = f['referencePoint'] - 1
                    assert 0 <= j < len(q['rows'])
                    assert f['deltaUm'] == f['readingUm'] - int(Decimal(q['rows'][j][2]) * 1000)
                elif 'deltaUm' in f:
                    assert f['deltaUm'] == f['readingUm'] - f['boundUm']
        rows.append(
            dict(
                id=k,
                first=r['risk'],
                gold=r['gold'],
                baseRisk=base['local'],
                basePending=base['manual'],
                manual=a['manual'],
                risk=a['local'],
                facts=a['facts'],
            )
        )
    stats = dict(
        reports=len(rows),
        exact=sum(d['risk'] == d['gold'] for d in rows),
        strict=sum(not d['manual'] and d['risk'] == d['gold'] for d in rows),
        manual=sum(bool(d['manual']) for d in rows),
        FP=sum(not d['gold'] and bool(d['risk']) for d in rows),
        FN=sum(bool(d['gold']) and not d['risk'] for d in rows),
        d2=sum(2 in d['risk'] and 2 in d['gold'] for d in rows),
        d2total=sum(2 in d['gold'] for d in rows),
    )
    probes = mutate(questions, ref, analyze)
    print('Known results', stats, 'mutations', sum(z['hit'] for z in probes), '/', len(probes))
    return dict(
        source=expected,
        counts=stats,
        rows=rows,
        mutations=probes,
        reverse=reverse_tests(questions, results, analyze),
    )


def main(a, b, c, d, e, f, dest):
    code = protocol.frozen()
    rounds = [replay(p, h) for p, h in zip([a, b, c, d, e, f], SCORES)]
    dest.mkdir(parents=True, exist_ok=True)
    print(
        protocol.seal(
            dest / 'replay13.json',
            protocol.packed(dict(kind='六轮已见题回放与人工构造变体', code=code, rounds=rounds)),
        )
    )


if __name__ == '__main__':
    if len(sys.argv) != 8 or not __debug__:
        raise SystemExit(
            "python scripts/replay13.py <首轮目录> <第二轮目录> <第三轮目录> <第四轮目录> <第五轮目录> <第六轮目录> <新输出目录>"
        )
    main(*map(Path, sys.argv[1:]))
