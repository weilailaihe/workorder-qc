"""Offline comparison after a prediction digest has already been published. Never modifies source."""

import hashlib, json, sys
from pathlib import Path


def load(p):
    return json.loads(p.read_bytes())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stats(rows):
    a = [(set(q['gold']), set(q['risk']), set(q['manual'])) for q in rows]
    n = len(a)

    def total(test):
        return sum(test(g, p, m) for g, p, m in a)

    return dict(
        reports=n,
        normal=total(lambda g, p, m: not g),
        exact=total(lambda g, p, m: g == p),
        strict=total(lambda g, p, m: g == p and not m),
        manual=total(lambda g, p, m: bool(m)),
        FP=total(lambda g, p, m: not g and bool(p)),
        FN=total(lambda g, p, m: bool(g) and not p),
        missed_no_flag=total(lambda g, p, m: bool(g) and not p and not m),
        extra=total(lambda g, p, m: len(p - g)),
        missed=total(lambda g, p, m: len(g - p)),
        sections=[
            dict(
                n=k,
                tp=total(lambda g, p, m: k in g & p),
                fp=total(lambda g, p, m: k in p - g),
                fn=total(lambda g, p, m: k in g - p),
                manual=total(lambda g, p, m: k in m),
            )
            for k in range(1, 9)
        ],
    )


def grade(pred, printed, answers, out):
    if digest(pred) != printed:
        raise ValueError('预测摘要有误')
    records = load(pred)['records']
    labels = load(answers)
    byid = {x['id']: x for x in labels}
    if (
        len(records) != len(labels)
        or len(byid) != len(records)
        or set(byid) != {x['id'] for x in records}
    ):
        raise ValueError('样本编号不一致')
    rows = []
    for r in records:
        x = r['result']
        y = byid[r['id']]
        for v in [y['gold'], x['local'], x['manual']]:
            if sorted(set(v)) != v or not all(type(i) is int and 1 <= i <= 8 for i in v):
                raise ValueError('段号格式不符')
        rows.append(dict(id=r['id'], gold=y['gold'], risk=x['local'], manual=x['manual']))
    result = dict(prediction=printed, answers=digest(answers), stats=stats(rows), rows=rows)
    with out.open('x', encoding='utf8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(result['stats'])


if __name__ == '__main__':
    grade(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
