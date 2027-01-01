"""Round-disjoint lexical control. This does not turn known data into a blind evaluation."""

import sys
from pathlib import Path
from collections import defaultdict, Counter
import blind121 as protocol

protocol.guarded()
from language12 import scan, clean


def skeleton(s):
    categories = {'id': '#', 'size': '@', 'count': '~'}
    return ''.join(
        categories.get(w.role, '0' if w.text.isdecimal() else w.text)
        for w in scan(clean(s))
        if w.role != 'break' and w.text != ' '
    )


def grams(s):
    text = '^' + s + '$'
    return {text[i : i + 3] for i in range(len(text) - 2)} or {text}


class Index:
    """Majority vote of the most similar same-section surface forms in other rounds."""

    def __init__(self, examples):
        self.labels = defaultdict(list)
        self.tokens = {}
        self.idx = defaultdict(list)
        for s, risk in examples:
            self.labels[s].append(risk)
            if s not in self.tokens:
                self.tokens[s] = grams(s)
                for word in self.tokens[s]:
                    self.idx[word].append(s)

    def query(self, s):
        if s in self.labels:
            labels = self.labels[s]
            return 1.0, 2 * sum(labels) > len(labels)
        g = grams(s)
        shared = Counter(k for w in g for k in self.idx[w])
        best = 0
        votes = []
        for k, v in shared.items():
            score = v / (len(g) + len(self.tokens[k]) - v)
            if score > best:
                best = score
                votes = []
            if score == best:
                votes.extend(self.labels[k])
        return best, 2 * sum(votes) > len(votes)


def count(rows, pred):
    tp = sum(x['actual'] and x[pred] for x in rows)
    fp = sum(not x['actual'] and x[pred] for x in rows)
    fn = sum(x['actual'] and not x[pred] for x in rows)
    return dict(n=len(rows), tp=tp, fp=fp, fn=fn, tn=len(rows) - tp - fp - fn)


def evaluate(root, replay, dest):
    code = protocol.frozen()
    res = protocol.load(replay.read_bytes())
    assert code == res['code'] and len(res['rounds']) == 5
    docs = []
    for i, rd in enumerate(res['rounds'], 1):
        qs, h = protocol.sets(root / str(i) / '题干', False)
        assert h == protocol.load((root / str(i) / 'commit.json').read_bytes())['questions']
        byid = {row['id']: row for row in rd['rows']}
        assert len(byid) == len(qs) == 200
        for q in qs:
            r = byid[q['id']]
            for n, line in enumerate(q['draft'], 1):
                docs.append(
                    dict(
                        fold=i,
                        number=q['id'],
                        section=n,
                        key=skeleton(line),
                        actual=n in r['gold'],
                        previous=n in r['baseRisk'],
                        current=n in r['risk'],
                        manual=n in r['manual'],
                    )
                )
    for i in range(1, 6):
        for n in range(1, 9):
            idx = Index((r['key'], r['actual']) for r in docs if r['fold'] != i and r['section'] == n)
            for r in docs:
                if r['fold'] == i and r['section'] == n:
                    score, vote = idx.query(r['key'])
                    r.update(
                        control=vote,
                        similarity=round(score, 5),
                        tier=(
                            'same'
                            if score == 1 and r['key'] in idx.labels
                            else 'near' if score >= 0.8 else 'far'
                        ),
                    )
    summary = []
    for i in range(6):
        for tier in ('same', 'near', 'far', 'all'):
            group = [x for x in docs if i in (0, x['fold']) and tier in ('all', x['tier'])]
            stats = {k: count(group, k) for k in ('previous', 'current', 'control')}
            summary.append(dict(fold=i, tier=tier, manual=sum(x['manual'] for x in group), **stats))
    assert len(docs) == 8000
    print(protocol.seal(dest, protocol.packed(dict(code=code, summary=summary, sections=docs))))


if __name__ == '__main__':
    evaluate(*map(Path, sys.argv[1:]))
