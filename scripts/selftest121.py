"""Evaluate development fixtures offline. Keep questions outside production code."""

import sys
from pathlib import Path
import blind121 as protocol

protocol.guarded()
import review12
import review121
from switch121 import compare

HASHES = {
    'dev': 'c991dba29cb996a8bad4dddfb44e1b1e7658dc0b78971a66ccfe686f066ee34a',
    'hold': 'd39b6fd60b3d8bf11844381a6310230a5176c1c8d457a122eba8fc754592743e',
}


def grade(questions, fn):
    results = []
    for q in questions:
        n = q['section']
        r = fn(q['rows'], q['draft'])
        assert r['needsHuman']
        results.append(
            dict(
                pair=q['pair'],
                section=n,
                risk=q['risk'],
                text=q['draft'][n - 1],
                local=r['local'],
                manual=r['manual'],
                facts=[f for f in r['facts'] if f['section'] == n],
            )
        )
    exact = [x for x in results if x['local'] == ([x['section']] if x['risk'] else [])]
    stats = dict(
        total=len(results),
        exact=len(exact),
        strict=sum(not r['manual'] for r in exact),
        falsePositive=sum(not x['risk'] and x['section'] in x['local'] for x in results),
        falseNegative=sum(x['risk'] and x['section'] not in x['local'] for x in results),
        pending=sum(bool(r['manual']) for r in results),
    )
    return dict(counts=stats, records=results)


def run(source, target):
    result = dict(code=protocol.frozen())
    for model in (review12, review121):
        entry = {}
        for name, h in HASHES.items():
            raw = (source / (name + '.json')).read_bytes()
            protocol.check(protocol.digest(raw) == h, '题目和固定版本不一致')
            entry[name] = grade(protocol.load(raw), model.analyze)
            print(model.__name__, name, entry[name]['counts'])
        entry['tables'] = list(compare(model.analyze))
        result[model.__name__] = entry
    print(protocol.seal(target, protocol.packed(result)))


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
